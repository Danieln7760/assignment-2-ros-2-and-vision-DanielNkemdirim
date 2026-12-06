
#!/usr/bin/env python3

from std_msgs.msg import String
from aisd_msgs.srv import Speak

import rclpy
from rclpy.node import Node


class SpeakClient(Node):

    def __init__(self):
        super().__init__('speak_client')

        # Enable or disable AI mode.
        self.declare_parameter('ai_mode', False)

        self.ai_mode = self.get_parameter(
            'ai_mode'
        ).value

        self.cli = self.create_client(
            Speak,
            'speak'
        )

        while not self.cli.wait_for_service(
            timeout_sec=1.0
        ):
            self.get_logger().info(
                'Waiting for Speak service...'
            )

        # Select the appropriate ROS 2 topic.
        if self.ai_mode:
            topic = 'ai_response'

            self.get_logger().info(
                'AI mode enabled.'
            )

        else:
            topic = 'words'

            self.get_logger().info(
                'Standard echo mode enabled.'
            )

        self.subscription = self.create_subscription(
            String,
            topic,
            self.listener_callback,
            10
        )

    def listener_callback(self, msg):

        self.get_logger().info(
            'Received: ' + msg.data
        )

        if self.ai_mode:
            text = msg.data

        else:
            text = 'I heard: "%s"' % msg.data

        self.send_request(text)

    def send_request(self, text):

        request = Speak.Request()
        request.words = text

        future = self.cli.call_async(request)

        future.add_done_callback(
            self.response_callback
        )

    def response_callback(self, future):

        try:
            response = future.result()

            self.get_logger().info(
                'Service response: ' + response.response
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


if __name__ == '__main__':
    main()
