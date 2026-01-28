# Sioyek TTS (Read Aloud) Extension

A Python extension for [Sioyek](https://sioyek.info/) that reads PDF text aloud using Google Text-to-Speech (gTTS). It supports sentence-by-sentence reading, navigation, and "click-to-read".

## Features
- **Smart Sentence Navigation:** Move forward/backward sentence by sentence.
- **Click-to-Read:** Shift+Click any text to start reading from there.
- **Auto-Interrupt:** Starting a new sentence immediately stops the previous one.
- **Caching:** Audio is cached locally for instant replay.

## Installation

1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Copy Script:**
    Place `read_aloud.py` in your Sioyek scripts directory (e.g., `~/.config/sioyek/scripts/`).

3.  **Configure `prefs_user.config`:**
    Add the following lines to your `prefs_user.config`. Replace the python path with your actual python executable path.

    ```config
    # Stop command
    new_command _tts_stop pkill -f read_aloud.py

    # TTS Commands
    new_command _tts_start /path/to/python /path/to/scripts/read_aloud.py start "%{sioyek_path}" "%{local_database}" "%{shared_database}" "%{file_path}"
    new_command _tts_next /path/to/python /path/to/scripts/read_aloud.py next "%{sioyek_path}" "%{local_database}" "%{shared_database}" "%{file_path}"
    new_command _tts_prev /path/to/python /path/to/scripts/read_aloud.py prev "%{sioyek_path}" "%{local_database}" "%{shared_database}" "%{file_path}"
    
    # Click to Read
    new_command _tts_click_start /path/to/python /path/to/scripts/read_aloud.py click_start "%{sioyek_path}" "%{local_database}" "%{shared_database}" "%{file_path}" "%{selected_text}"
    shift_click_command _tts_click_start
    ```

4.  **Configure `keys_user.config`:**
    Bind the commands to your preferred keys.

    ```config
    _tts_start T
    _tts_next <A-j>
    _tts_prev <A-k>
    _tts_stop <C-s>
    ```

## Usage
- **T**: Start reading the current page.
- **Alt + j**: Read next sentence.
- **Alt + k**: Read previous sentence.
- **Shift + Click**: Read the sentence you clicked on.
- **Ctrl + s**: Stop reading.

## Logs & Cache
- Logs are saved to `~/.config/sioyek/scripts/tts_debug.log`
- Audio cache is stored in `~/.config/sioyek/scripts/tts_cache/`
