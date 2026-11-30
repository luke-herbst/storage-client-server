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

def recvall(sock, n):
    data = b""

    while len(data) < n:
        chunk = sock.recv(n - len(data))

        if not chunk:
            raise ConnectionError("Connection closed")

        data += chunk

    return data

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
	s.bind((HOST, PORT))
	s.listen()
	print(f"server listening on {HOST}:{PORT}...")

	conn, addr = s.accept()
	with conn:
		print(f"Connected by {addr}")

		while True:
			header_bytes = recvall(conn, HEADER.size)

			magic, version, opcode, request_id, block_num, payload_len, status = HEADER.unpack(header_bytes)

			if opcode == WRITE:
				data = recvall(conn, payload_len)
				print(f"Received WRITE for block {block_num}, {len(data)} bytes")

			elif opcode == READ:
				print(f"Received READ for block {block_num}")

			elif opcode == INFO:
				print(f"Received INFO for block {block_num}")

			else:
				print("Unknown opcode")
			


def handle_read():
	return

def handle_write():
	return

def handle_info():
	return
