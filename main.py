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
from rich.table import Table

FLAGS = flags.FLAGS

flags.DEFINE_integer(
    'note_bias',
    12,
    'Bias to add to MIDI note numbers',
)


class ChordPlayer:
    """Handles playing musical chords via MIDI."""

    def __init__(self, device_name, note_bias):
        """Initializes the ChordPlayer with a specific MIDI device and note bias."""
        self.previous_chord = None
        self.current_chord_symbol = "None"
        self.note_bias = note_bias
        self.midi_out = mido.open_output(device_name)

    def all_notes_off(self):
        """Sends note_off messages for all 128 MIDI notes."""
        for note in range(128):
            self.midi_out.send(mido.Message('note_off', note=note))

    def __call__(self, chord_symbol):
        """Plays a musical chord represented by a symbol string."""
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


class ChordSelector:
    """Determines which chord to play based on emotional valence and arousal levels."""

    def __init__(self, chord_player: ChordPlayer):
        """Initializes the ChordSelector with a ChordPlayer instance."""
        self.chord_player = chord_player
        self.current_chord = None

    def __call__(self, valence: float, arousal: float):
        """Maps normalized valence and arousal values (0.0 to 1.0) to a musical chord."""
        margin_size = 0.35
        # Logic to pick the chord only in the four corners
        if valence < margin_size and arousal > (1 - margin_size):
            target_chord = "Dm"
        elif valence > (1 - margin_size) and arousal > (1 - margin_size):
            target_chord = "G"
        elif valence < margin_size and arousal < margin_size:
            target_chord = "Am"
        elif valence > (1 - margin_size) and arousal < margin_size:
            target_chord = "C"
        else:
            # Not in one of the corners, keep previous chord
            return

        if target_chord != self.current_chord:
            self.chord_player(target_chord)
            self.current_chord = target_chord


def main(argv):
    """Main application loop to stream LSL data and control MIDI output."""
    del argv

    # Setup lsl
    streams = pylsl.resolve_streams()
    console = Console()

    if not streams:
        console.print("[bold red]No LSL streams found. Exiting.[/bold red]")
        return

    console.print("[bold]Available LSL streams:[/bold]")
    for index, lsl_info in enumerate(streams):
        console.print(f"{index}: {lsl_info.name()}")

    stream_idx = int(console.input("Select LSL device index: "))
    stream = pylsl.StreamInlet(streams[stream_idx])

    # Setup midi
    midi_outputs = mido.get_output_names()

    if not midi_outputs:
        console.print(
            "[bold red]No MIDI output devices found. Exiting.[/bold red]")
        return

    console.print("\n[bold]Available MIDI output devices:[/bold]")
    for index, midi_name in enumerate(midi_outputs):
        console.print(f"{index}: {midi_name}")

    midi_idx = int(console.input("Select MIDI device index: "))
    selected_midi_device = midi_outputs[midi_idx]

    chord_player = ChordPlayer(selected_midi_device, FLAGS.note_bias)
    atexit.register(chord_player.all_notes_off)

    chord_selector = ChordSelector(chord_player)
    layout = Layout()
    layout.split_column(Layout(name="chord", size=3),
                        Layout(name="plot", size=15))

    def get_valence_arousal_plot(valence, arousal):
        """Creates a rich Panel containing a grid visualization of the current emotion state."""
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

        grid_str = "\n".join(lines)

        table = Table(show_header=False,
                      show_edge=False,
                      box=None,
                      padding=(0, 1))
        table.add_row("[bold]Dm[/bold]", grid_str, "[bold]G[/bold]")
        table.add_row("[bold]Am[/bold]", "", "[bold]C[/bold]")

        # Add labels
        return Panel(
            table,
            title="Valence (X) / Arousal (Y)",
            subtitle=f"Valence: {valence:.2f} | Arousal: {arousal:.2f}",
        )

    with Live(layout, refresh_per_second=10) as live:
        while True:
            sample, _ = stream.pull_sample(timeout=1.0)
            if sample is None:
                continue
            valence, arousal = sample[:2]

            arousal_normalized = (arousal + 1) / 2
            valence_normalized = (valence + 1) / 2

            chord_selector(valence_normalized, arousal_normalized)

            layout["plot"].update(
                get_valence_arousal_plot(valence_normalized,
                                         arousal_normalized))

            lsl_device_name = stream.info().name()
            layout["chord"].update(
                Panel(
                    f"Current Chord: [bold yellow blink]{chord_player.current_chord_symbol}[/bold yellow blink] | "
                    f"MIDI: {selected_midi_device} | LSL: {lsl_device_name}"))


if __name__ == '__main__':
    app.run(main)
