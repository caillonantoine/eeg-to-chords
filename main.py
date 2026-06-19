import music21
import mido
from absl import app
from absl import flags
import pylsl
import atexit
from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from rich.console import Console

FLAGS = flags.FLAGS

flags.DEFINE_enum(
    'midi_device',
    'IAC Driver Bus 1',
    mido.get_output_names(),
    'Name of the MIDI output device',
)

flags.DEFINE_integer(
    'note_bias',
    12,
    'Bias to add to MIDI note numbers',
)


class ChordPlayer:

    def __init__(self, device_name, note_bias):
        self.previous_chord = None
        self.current_chord_symbol = "None"
        self.note_bias = note_bias
        self.midi_out = mido.open_output(device_name)

    def all_notes_off(self):
        for note in range(128):
            self.midi_out.send(mido.Message('note_off', note=note))

    def __call__(self, chord_symbol):
        self.current_chord_symbol = chord_symbol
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


class ChordTrigger:

    def __init__(self, chord_player: ChordPlayer, low_threshold: float,
                 high_threshold: float, chords: list[str]):
        if len(chords) < 2:
            raise ValueError("ChordTrigger requires at least two chords.")
        self.state = False
        self.low_threshold = low_threshold
        self.high_threshold = high_threshold
        self.chords = chords
        self.chord_player = chord_player

    @property
    def chord_index(self):
        return 1 if self.state else 0

    def __call__(self, value: float, force=False):
        threshold = 0.5

        if (self.state
                and value < self.low_threshold) or (force
                                                    and value < threshold):
            self.state = False
            self.chord_player(self.chords[0])
        elif (not self.state
              and value > self.high_threshold) or (force
                                                   and value >= threshold):
            self.state = True
            self.chord_player(self.chords[1])


def main(argv):
    del argv

    # Setup lsl
    streams = pylsl.resolve_streams()
    console = Console()
    for index, lsl_info in enumerate(streams):
        console.print(f"{index}: {lsl_info.name()}")

    stream_idx = int(console.input("Device index: "))
    stream = pylsl.StreamInlet(streams[stream_idx])

    chord_player = ChordPlayer(FLAGS.midi_device, FLAGS.note_bias)
    atexit.register(chord_player.all_notes_off)

    chord_trigger = ChordTrigger(chord_player, .2, .8, ["Am", "Dm"])
    layout = Layout()
    layout.split_column(Layout(name="chord", size=3),
                        Layout(name="plot", size=12))

    def get_valence_arousal_plot(valence, arousal):
        grid_size = 10
        x = int(valence * (grid_size - 1))
        y = int(arousal * (grid_size - 1))

        lines = []
        # Arousal increases upwards (y), Valence increases rightwards (x)
        for row in range(grid_size - 1, -1, -1):
            line = []
            for col in range(grid_size):
                if col == x and row == y:
                    line.append("[bold red]●[/bold red]")
                else:
                    line.append(".")
            lines.append(" ".join(line))

        # Add labels
        return Panel(
            "\n".join(lines),
            title="Valence (X) / Arousal (Y)",
            subtitle=f"Valence: {valence:.2f} | Arousal: {arousal:.2f}",
        )

    with Live(layout, refresh_per_second=10) as live:
        first_run = True
        while True:
            sample, _ = stream.pull_sample()
            valence, arousal = sample[:2]

            arousal_normalized = (arousal + 1) / 2
            valence_normalized = (valence + 1) / 2

            if first_run:
                chord_trigger(arousal_normalized, force=True)
                first_run = False
            else:
                chord_trigger(arousal_normalized)

            layout["plot"].update(
                get_valence_arousal_plot(valence_normalized,
                                         arousal_normalized))

            lsl_device_name = stream.info().name()
            layout["chord"].update(
                Panel(
                    f"Current Chord: [bold yellow]{chord_player.current_chord_symbol}[/bold yellow] | "
                    f"MIDI: {FLAGS.midi_device} | LSL: {lsl_device_name}"))


if __name__ == '__main__':
    app.run(main)
