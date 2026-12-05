
#!/usr/bin/env python3

from ament_index_python.packages import get_package_share_directory
from sys import byteorder
from array import array
from struct import pack
import sys
import os

import pyaudio
import wave
import audioop

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


THRESHOLD = 500
CHUNK_SIZE = 1024
FORMAT = pyaudio.paInt16
audio_instance = None
audio_stream = None

class RecordingPublisher(Node):

    def __init__(self):
        super().__init__('recording_publisher')

        self.publisher_ = self.create_publisher(
            String, 'recording', 10
        )

        self.listening = False
        self.create_timer(1, self.listen)

    def listen(self):

        if self.listening:
            return

        self.listening = True

        audio_path = get_package_share_directory(
            'aisd_hearing'
        ) + "/recordings"

        os.makedirs(audio_path, exist_ok=True)

        device = find_device(sys.argv)
        rate = 16000

        while rclpy.ok():

            current_time = str(
                self.get_clock().now().nanoseconds
            )

            audio_file = "{}/{}.wav".format(
                audio_path, current_time
            )

            self.get_logger().info("Listening...")

            try:
                record_to_file(
                    audio_file,
                    rate=rate,
                    device=device
                )

            except Exception as e:
                self.get_logger().error(str(e))
                sys.exit(1)

            # Publish the location of the recorded audio.
            msg = String()
            msg.data = audio_file
            self.publisher_.publish(msg)

            self.get_logger().info(
                "Recording published: " + audio_file
            )


# Six audio functions adapted from unr_deepspeech_client.py.
# See unr_deepspeech_LICENSE for attribution.

def is_silent(snd_data):
    """Check whether audio is below the threshold."""
    return max(abs(i) for i in snd_data) < THRESHOLD


def normalize(snd_data):
    """Normalize the audio volume."""

    MAXIMUM = 16384
    peak = max(abs(i) for i in snd_data)

    if peak == 0:
        return snd_data

    times = float(MAXIMUM) / peak
    r = array('h')

    for i in snd_data:
        r.append(int(i * times))

    return r


def trim(snd_data):
    """Remove silence from both ends."""

    def _trim(snd_data):

        snd_started = False
        r = array('h')

        for i in snd_data:

            if not snd_started and abs(i) > THRESHOLD:
                snd_started = True
                r.append(i)

            elif snd_started:
                r.append(i)

        return r

    snd_data = _trim(snd_data)

    snd_data.reverse()
    snd_data = _trim(snd_data)
    snd_data.reverse()

    return snd_data


def add_silence(snd_data, seconds, rate):
    """Add silence before and after the recording."""

    r = array(
        'h',
        [0 for i in range(int(seconds * rate))]
    )

    r.extend(snd_data)

    r.extend(
        [0 for i in range(int(seconds * rate))]
    )

    return r


def record(rate, device):
    """Record audio using a persistent microphone stream."""

    global audio_instance, audio_stream

    # Initialize PyAudio only once.
    if audio_instance is None:
        audio_instance = pyaudio.PyAudio()

    # Open the microphone stream only once.
    if audio_stream is None:
        audio_stream = audio_instance.open(
            format=FORMAT,
            channels=1,
            rate=rate,
            input=True,
            frames_per_buffer=CHUNK_SIZE,
            input_device_index=device
        )

    num_silent = 0
    snd_started = False
    r = array('h')

    while rclpy.ok():

        snd_data = array(
            'h',
            audio_stream.read(
                CHUNK_SIZE,
                exception_on_overflow=False
            )
        )

        if byteorder == 'big':
            snd_data.byteswap()

        silent = is_silent(snd_data)

        # Ignore silence before speech begins.
        if not snd_started and silent:
            continue

        r.extend(snd_data)

        if not silent:
            snd_started = True
            num_silent = 0

        elif snd_started:
            num_silent += 1

        # Finish recording after approximately two seconds.
        if snd_started and num_silent > 30:
            break

    if not r:
        raise InterruptedError("Recording stopped")

    sample_width = audio_instance.get_sample_size(FORMAT)

    r = normalize(r)
    r = trim(r)
    r = add_silence(r, 0.5, rate)

    return sample_width, r 

def record_to_file(path, rate, device):
    """Save recorded audio as a WAV file."""

    sample_width, data = record(rate, device)

    if rate != 16000:

        data_16kHz = audioop.ratecv(
            data, sample_width, 1, rate, 16000, None
        )[0]

    else:

        data_16kHz = pack(
            '<' + ('h' * len(data)), *data
        )

    with wave.open(path, 'wb') as wf:

        wf.setnchannels(1)
        wf.setsampwidth(sample_width)
        wf.setframerate(16000)
        wf.writeframes(data_16kHz)


def find_device(args):
    """Find the microphone input device."""

    p = pyaudio.PyAudio()

    try:

        if len(args) > 1 and args[1] != "--ros-args":

            if args[1] == "-1":

                print("Available input devices:")

                for i in range(p.get_device_count()):

                    info = p.get_device_info_by_index(i)

                    if info['maxInputChannels'] > 0:
                        print(i, "-", info['name'])

                sys.exit(0)

            return int(args[1])

        info = p.get_default_input_device_info()
        device = int(info['index'])

        print("Using device:", device)

        return device

    finally:
        p.terminate()


def main(args=None):

    global audio_instance, audio_stream

    rclpy.init(args=args)

    recording_publisher = RecordingPublisher()

    try:
        rclpy.spin(recording_publisher)

    except KeyboardInterrupt:
        pass

    finally:

        # Release microphone resources when the node stops.
        if audio_stream is not None:
            audio_stream.stop_stream()
            audio_stream.close()
            audio_stream = None

        if audio_instance is not None:
            audio_instance.terminate()
            audio_instance = None

        recording_publisher.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

if __name__ == "__main__":
    main()
