import unittest
from unittest.mock import patch, MagicMock
import socket
from engine_v2.windows_transport import Interface
class TransportTests(unittest.TestCase):
    @patch("engine_v2.windows_transport.os.name","nt")
    @patch("engine_v2.windows_transport.socket.socket")
    @patch("engine_v2.windows_transport.socket.getaddrinfo")
    def test_route(self,resolve,create):
        resolve.return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,"",("192.0.2.1",443))]
        s=create.return_value
        s.getsockname.return_value=("192.0.2.2",1234)
        i=Interface("Wi-Fi",7,"192.0.2.2")
        self.assertIs(i.connect(("example.com",443),10),s)
        s.setsockopt.assert_called_once_with(socket.IPPROTO_IP,31,socket.htonl(7))
        s.bind.assert_called_once_with(("192.0.2.2",0))
        s.connect.assert_called_once_with(("192.0.2.1",443))
        s.connect.side_effect=OSError("unreachable")
        with self.assertRaises(OSError): i.connect(("example.com",443),10)
        s.close.assert_called()
