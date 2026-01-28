import sys
import os
import json
import hashlib
import time
import subprocess
from datetime import datetime
from gtts import gTTS
import pygame
import fitz  # pymupdf
import nltk

# Logging setup
DEBUG_LOG_FILE = os.path.expanduser("~/.config/sioyek/scripts/tts_debug.log")

def log(msg):
    with open(DEBUG_LOG_FILE, "a") as f:
        f.write(f"[{datetime.now()}] {msg}\n")

# Kill other instances of this script
def kill_previous_instances():
    mypid = os.getpid()
    try:
        # Get list of pids for this script name
        output = subprocess.check_output(["pgrep", "-f", "read_aloud.py"]).decode().split()
        for pid in output:
            if int(pid) != mypid:
                log(f"Killing previous instance: {pid}")
                os.system(f"kill -9 {pid} 2>/dev/null")
    except Exception as e:
        # pgrep returns non-zero if no matches found, which is fine
        pass

kill_previous_instances()
log("Script initialized.")

# Ensure NLTK data is available
try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    log("Downloading NLTK punkt_tab...")
    nltk.download('punkt_tab', quiet=True)

try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    log("Downloading NLTK punkt...")
    nltk.download('punkt', quiet=True)

# Configuration
STATE_FILE = os.path.expanduser("~/.config/sioyek/scripts/tts_state.json")
AUDIO_CACHE_DIR = os.path.expanduser("~/.config/sioyek/scripts/tts_cache")
os.makedirs(AUDIO_CACHE_DIR, exist_ok=True)

from sioyek.sioyek import Sioyek, clean_path

def get_sentences(text):
    """Splits text into sentences."""
    if not text:
        return []
    try:
        return nltk.sent_tokenize(text)
    except Exception as e:
        log(f"Error in sent_tokenize: {e}")
        return text.split('.') # Fallback

def play_audio(text):
    """Generates (if needed) and plays audio for the text."""
    if not text.strip():
        log("Empty text, skipping audio.")
        return

    # Create a unique filename for this text to cache it
    file_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
    audio_path = os.path.join(AUDIO_CACHE_DIR, f"{file_hash}.mp3")

    if not os.path.exists(audio_path):
        log(f"Generating audio for: {text[:20]}...")
        try:
            tts = gTTS(text=text, lang='en')
            tts.save(audio_path)
        except Exception as e:
            log(f"Error generating TTS: {e}")
            return

    try:
        log(f"Playing audio: {audio_path}")
        pygame.mixer.init()
        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()
        
        # Wait for playback to finish
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
            
    except Exception as e:
        log(f"Error playing audio: {e}")

def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {}

def save_state(state):
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f)

def main():
    log(f"Args: {sys.argv}")
    if len(sys.argv) < 5:
        log("Usage error: Missing arguments")
        print("Usage: python read_aloud.py [command] [sioyek_path] [local_db] [shared_db] [file_path]")
        return

    command = sys.argv[1] # start, next, prev
    sioyek_path = sys.argv[2].strip('"')
    local_db = sys.argv[3].strip('"')
    shared_db = sys.argv[4].strip('"')
    file_path = sys.argv[5].strip('"')

    try:
        sioyek = Sioyek(sioyek_path, local_db, shared_db)
        
        # Reload doc to get text
        log(f"Opening PDF: {file_path}")
        doc = fitz.open(file_path)
        
        state = load_state()
        file_state = state.get(file_path, {"page": 0, "sent_idx": 0})
        
        current_page_idx = file_state["page"]
        current_sent_idx = file_state["sent_idx"]
        log(f"Current State -> Page: {current_page_idx}, Sent: {current_sent_idx}")

        # Extract text from the current page
        if current_page_idx >= len(doc):
            current_page_idx = len(doc) - 1
            
        page_text = doc[current_page_idx].get_text()
        sentences = get_sentences(page_text)
        log(f"Found {len(sentences)} sentences on page {current_page_idx}")
        
        if not sentences:
            log("No text found on this page.")
            print("No text found on this page.")
            return

        # Handle Commands
        if command == "next":
            current_sent_idx += 1
            if current_sent_idx >= len(sentences):
                current_sent_idx = 0
                current_page_idx += 1
                if current_page_idx >= len(doc):
                    print("End of document.")
                    return
                # Recalculate sentences for new page
                page_text = doc[current_page_idx].get_text()
                sentences = get_sentences(page_text)
                log(f"Advanced to next page {current_page_idx}")

        elif command == "prev":
            current_sent_idx -= 1
            if current_sent_idx < 0:
                current_page_idx -= 1
                if current_page_idx < 0:
                    current_page_idx = 0
                    current_sent_idx = 0
                else:
                    # Go to last sentence of prev page
                    page_text = doc[current_page_idx].get_text()
                    sentences = get_sentences(page_text)
                    current_sent_idx = max(0, len(sentences) - 1)
                    log(f"Went back to prev page {current_page_idx}")

        elif command == "start":
            # Just read current position
            pass

        elif command == "click_start":
            if len(sys.argv) > 6:
                clicked_text = sys.argv[6].strip('"')
                log(f"Clicked Text: {clicked_text[:50]}...")
                
                # 1. Try to find this text in the current page sentences
                found = False
                best_match_idx = -1
                
                # Simple substring match
                for i, sent in enumerate(sentences):
                    if clicked_text in sent or sent in clicked_text:
                        best_match_idx = i
                        found = True
                        break
                
                # 2. If not found on current page, search the document (expensive? optimize later)
                # Actually, if the user clicks, they are likely looking at the page they clicked.
                # Sioyek doesn't tell us which page was clicked easily.
                # But we can search the whole doc for this specific string.
                if not found:
                    log("Text not found on current state page, searching document...")
                    # Limit search to avoid hanging on large docs
                    # We can use doc.search_page_for(p, text)
                    
                    # Heuristic: Start from current page and expand out
                    search_radius = 50 
                    start_p = max(0, current_page_idx - search_radius)
                    end_p = min(len(doc), current_page_idx + search_radius)
                    
                    for p_idx in range(len(doc)): # Search everywhere for now, pymupdf is fast
                         # Optimization: search for the exact string
                        page = doc[p_idx]
                        if page.search_for(clicked_text):
                            current_page_idx = p_idx
                            log(f"Found text on page {p_idx}")
                            
                            # Now find the specific sentence on that page
                            page_text = page.get_text()
                            sentences = get_sentences(page_text)
                            for i, sent in enumerate(sentences):
                                if clicked_text in sent or sent in clicked_text:
                                    current_sent_idx = i
                                    break
                            else:
                                current_sent_idx = 0 # Fallback
                            found = True
                            break
                    
                    if not found:
                        log("Text not found in document.")
                        return # Don't play anything
                
                if found and best_match_idx != -1:
                    current_sent_idx = best_match_idx

        # Validate index
        if current_sent_idx >= len(sentences):
            current_sent_idx = 0

        target_sentence = sentences[current_sent_idx]
        log(f"Target Sentence ({current_sent_idx}): {target_sentence[:30]}...")

        # Save new state
        file_state["page"] = current_page_idx
        file_state["sent_idx"] = current_sent_idx
        state[file_path] = file_state
        save_state(state)

        # Speak
        play_audio(target_sentence)
        
        # Update Status
        clean_text = target_sentence.replace('\n', ' ').strip()
        status_msg = f"TTS: {clean_text[:60]}..."
        log(f"Setting status: {status_msg}")
        sioyek.set_status_string(status_msg)
        
    except Exception as e:
        log(f"CRITICAL ERROR: {e}")
        import traceback
        log(traceback.format_exc())

if __name__ == "__main__":
    main()