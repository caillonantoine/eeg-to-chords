import pytest
from unittest.mock import MagicMock, patch
from main import ChordPlayer, ChordSelector

class TestChordPlayer:
    @patch('mido.open_output')
    def test_init(self, mock_open_output):
        device_name = 'test_device'
        note_bias = 12
        player = ChordPlayer(device_name, note_bias)
        mock_open_output.assert_called_once_with(device_name)
        assert player.note_bias == note_bias
        assert player.current_chord_symbol == "None"

    @patch('mido.open_output')
    def test_all_notes_off(self, mock_open_output):
        mock_midi = MagicMock()
        mock_open_output.return_value = mock_midi
        player = ChordPlayer('test_device', 0)
        player.all_notes_off()
        assert mock_midi.send.call_count == 128

    @patch('mido.open_output')
    @patch('music21.harmony.ChordSymbol')
    def test_call_plays_chord(self, mock_chord_symbol, mock_open_output):
        mock_midi = MagicMock()
        mock_open_output.return_value = mock_midi
        player = ChordPlayer('test_device', 0)
        
        # Mocking chord notes
        mock_note = MagicMock()
        mock_note.pitch.midi = 60
        mock_chord_symbol.return_value = [mock_note]
        
        player("C")
        
        assert mock_midi.send.called
        assert player.current_chord_symbol == "C"

class TestChordSelector:
    @patch('main.ChordPlayer')
    def test_selector_logic(self, mock_chord_player):
        selector = ChordSelector(mock_chord_player)
        
        # Test corners
        # Dm: valence < 0.35, arousal > 0.65
        selector(0.1, 0.9)
        mock_chord_player.assert_called_with("Dm")
        
        # G: valence > 0.65, arousal > 0.65
        selector(0.9, 0.9)
        mock_chord_player.assert_called_with("G")
        
        # Am: valence < 0.35, arousal < 0.35
        selector(0.1, 0.1)
        mock_chord_player.assert_called_with("Am")
        
        # C: valence > 0.65, arousal < 0.35
        selector(0.9, 0.1)
        mock_chord_player.assert_called_with("C")
        
        # Middle (no change)
        mock_chord_player.reset_mock()
        selector(0.5, 0.5)
        mock_chord_player.assert_not_called()
