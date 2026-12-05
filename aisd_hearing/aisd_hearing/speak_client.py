#!/usr/bin/env python3

from std_msgs.msg import String
from aisd_msgs.srv import Speak

import rclpy
from rclpy.node import Node


class SpeakClient(Node):

    def __init__(self):
        super().__init__('speak_client')

        # Create a client for the Speak service.
        self.cli = self.create_client(Speak, 'speak')

        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for Speak service...')

        # Subscribe to words recognized by Whisper.
        self.subscription = self.create_subscription(
            String,
            'words',
            self.listener_callback,
            10
        )

    def listener_callback(self, msg):

        self.get_logger().info('I heard: "%s"' % msg.data)

        self.send_request('I heard: "%s"' % msg.data)

    def send_request(self, text):

        request = Speak.Request()
        request.words = text

        # Send an asynchronous service request.
        future = self.cli.call_async(request)
        future.add_done_callback(self.response_callback)

    def response_callback(self, future):

        try:
            response = future.result()

            self.get_logger().info(
                "Service response: " + response.response
            )

        except Exception as e:
            self.get_logger().error(str(e))


def main(args=None):

    rclpy.init(args=args)

    speak_client = SpeakClient()

    try:
        rclpy.spin(speak_client)

    except KeyboardInterrupt:
        pass

    finally:
        speak_client.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
