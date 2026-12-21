"""Decode a generated WAV through Whisper without fetching a model."""
import io
import wave

from faster_whisper.audio import decode_audio


def test_decode():
    wav = io.BytesIO()
    with wave.open(wav, 'wb') as stream:
        stream.setparams((1, 2, 16000, 0, 'NONE', 'NONE'))
        stream.writeframes(bytes([0, 32]) * 16000)
    wav.seek(0)
    samples = decode_audio(wav, sampling_rate=16000)
    assert samples.shape == (16000,), samples.shape
    assert abs(float(samples.mean()) - 0.25) < 0.001, samples.mean()


if __name__ == '__main__':
    test_decode()
    print('Whisper decoded one second of PCM audio')
