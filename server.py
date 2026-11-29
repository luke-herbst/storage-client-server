import socket
import argparse
import struct

HEADER = struct.Struct("!4sBBIIIH")

MAGIC = b"ZDSK"
VERSION = 1

# Message types
READ       = 1
WRITE      = 2
INFO       = 3

READ_RESP  = 4
WRITE_RESP = 5
INFO_RESP  = 6

ERROR      = 7

# Status codes
OK              = 0
INVALID_BLOCK   = 1
INVALID_LENGTH  = 2
UNKNOWN_OPCODE  = 3
IO_ERROR        = 4
MALFORMED       = 5

parser = argparse.ArgumentParser()
parser.add_argument("--server")

args = parser.parse_args()
server = args.server.split(":")

HOST = server[0]
PORT = int(server[1])

def recvall(sock, bufsize=4096):
    chunks = []
    while True:
        chunk = sock.recv(bufsize)
        if not chunk:  # Empty bytes object indicates connection closed
            break
        chunks.append(chunk)
    return b"".join(chunks)

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
	s.bind((HOST, PORT))
	s.listen()
	print(f"server listening on {HOST}:{PORT}...")

	conn, addr = s.accept()
	with conn:
		print(f"Connected by {addr}")

		while True:
			header_bytes = recvall(s, HEADER.size)

			magic, version, opcode, request_id, block_num, payload_len, status = HEADER.unpack(header_bytes)
			


def handle_read():
	return

def handle_write():
	return

def handle_info():
	return
