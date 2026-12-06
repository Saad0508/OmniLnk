"""Explicit IPv4 interface routing; never silently use the default route."""
import socket
import os
from dataclasses import dataclass
@dataclass(frozen=True)
class Interface:
    name: str
    index: int
    address: str
    def __post_init__(self):
        socket.inet_pton(socket.AF_INET,self.address)
        if self.index<=0: raise ValueError("Invalid interface index")
    def connect(self,address,timeout=None,source_address=None):
        if os.name!="nt": raise OSError("Windows required")
        last=None
        for family,kind,proto,_,remote in socket.getaddrinfo(*address,socket.AF_INET,socket.SOCK_STREAM):
            s=socket.socket(family,kind,proto)
            try:
                s.settimeout(timeout)
                s.setsockopt(socket.IPPROTO_IP,31,socket.htonl(self.index))
                s.bind((self.address,0))
                s.connect(remote)
                if s.getsockname()[0]!=self.address: raise OSError("Source mismatch")
                return s
            except OSError as exc:
                last=exc
                s.close()
        raise last or OSError("No IPv4 endpoint")
