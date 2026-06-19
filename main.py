import music21
import mido
from absl import app
from absl import flags
import time

FLAGS = flags.FLAGS
flags.DEFINE_string('midi_device', 'IAC Driver Bus 1',
                    'Name of the MIDI output device')
flags.DEFINE_integer('note_bias', 12, 'Bias to add to MIDI note numbers')


class ChordPlayer:

    def __init__(self, device_name, note_bias):
        self.previous_chord = None
        self.note_bias = note_bias
        self.midi_out = mido.open_output(device_name)

    def __call__(self, chord_symbol):
        print(chord_symbol)
        if self.previous_chord:
            for note in self.previous_chord:
                # Use note_off to turn off the actual notes that were turned on
                msg = mido.Message('note_off',
                                   note=int(note.pitch.midi) + self.note_bias)
                self.midi_out.send(msg)

        current_chord = music21.harmony.ChordSymbol(chord_symbol)

        for note in current_chord:
            msg = mido.Message('note_on',
                               note=int(note.pitch.midi) + self.note_bias,
                               velocity=64)
            self.midi_out.send(msg)

        self.previous_chord = current_chord


def main(argv):
    chord = ChordPlayer(
        FLAGS.midi_device,
        FLAGS.note_bias,
    )

    try:
        while True:
            chord("Am")
            time.sleep(4)
            chord("Dm")
            time.sleep(4)
    except KeyboardInterrupt:
        print("\nStopping...")
        for note in range(128):
            # Use note_off for turning off notes
            chord.midi_out.send(mido.Message('note_off', note=note))


if __name__ == '__main__':
    app.run(main)
