"""One fixed DNS question and one HTTP request on the synthetic client."""
import http.client
import os
import socket
import struct

target = "203.0.113.10"
name = "www.atlas.test"
request_id = os.urandom(2)
query = request_id + struct.pack("!5H", 0x0100, 1, 0, 0, 0)
query += b"\x03www\x05atlas\x04test\x00\x00\x01\x00\x01"
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.settimeout(4)
    s.connect((target,53))
    s.send(query)
    reply = s.recv(512)
flags,questions,answers,authority,extra = struct.unpack("!5H",reply[2:12])
# The bundled dnsmasq returns one compressed A answer without extra sections.
if (reply[:2]!=request_id or flags & 0x820f != 0x8000 or
    (questions,answers,authority,extra)!=(1,1,0,0) or
    reply[12:len(query)]!=query[12:] or reply[-6:]!=b"\x00\x04"+socket.inet_aton(target)):
    raise SystemExit("Unexpected DNS answer")
resolved = socket.inet_ntoa(reply[-4:])
http = http.client.HTTPConnection(resolved,8080,timeout=4)
http.request("GET","/",headers={"Host":name})
response = http.getresponse()
if response.status!=200 or response.read()!=b"Internet Atlas online\n":
    raise SystemExit("Unexpected HTTP response")
http.close()
print(f"DNS {name} A {resolved}  ·  HTTP 200  ·  body verified")
