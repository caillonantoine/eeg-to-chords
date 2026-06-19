# EEG to Chords

EEG to Chords is a real-time musical generation tool that maps affective data (valence and arousal) from an LSL (Lab Streaming Layer) stream to MIDI chords. It includes a real-time console visualization of the affective space.

## Requirements

- Python 3.x
- `uv` (for dependency management)
- A MIDI output device (e.g., software synth or hardware instrument)
- An LSL stream providing valence and arousal data
- [Magenta Realtime 2 JAM](https://storage.googleapis.com/magenta-rt-public/magenta-rt-2/downloads/MRT2%20-%20Jam.zip) application, run in **SOLO** mode (default settings are recommended).

## Installation

This project uses `uv` for dependency management.

1. Clone the repository.
2. Install dependencies:
   ```bash
   uv sync
   ```

## Running the Application

To run the application, use `uv`:

```bash
uv run main.py
```

The application will prompt you to select an LSL stream and a MIDI output device from the available options.

## LSL Stream Requirements

The application expects an LSL stream with at least two channels representing valence and arousal.

- **Channel 0**: Valence (float, -1.0 to 1.0)
- **Channel 1**: Arousal (float, -1.0 to 1.0)

## Example

You can watch a recording of the experiment at: https://www.youtube.com/watch?v=fjofcdGUvZ0
