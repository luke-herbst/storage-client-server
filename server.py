import os
import socket
import argparse
import struct
import zlib
import json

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
parser.add_argument("--port")
parser.add_argument("--dir")
parser.add_argument("--blocks")
args = parser.parse_args()

PORT = int(args.port)
DIR = args.dir
BLOCKS = int(args.blocks)

HOST = 'localhost'

def recvall(sock, n):
    data = b""

    while len(data) < n:
        chunk = sock.recv(n - len(data))

        if not chunk:
            raise ConnectionError("Connection closed")

        data += chunk

    return data

def handle_read():
	return

def handle_write():
	data = recvall(conn, payload_len)
	compressed_data = zlib.compress(data)
	with open(data_path, "ab") as f:
		f.write(compressed_data)
	
def handle_info():
	return


if __name__ == "__main__":
	with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
		s.bind((HOST, PORT))
		s.listen()
		print(f"server listening on {HOST}:{PORT}...")

		os.makedirs(DIR, exist_ok=True)
		data_path = os.path.join(DIR, "data.bin")
		index_path = os.path.join(DIR, "index.bin")

		conn, addr = s.accept()
		with conn:
			print(f"Connected by {addr}")

			while True:
				header_bytes = recvall(conn, HEADER.size)

				magic, version, opcode, request_id, block_num, payload_len, status = HEADER.unpack(header_bytes)

				if opcode == WRITE:
					handle_write()
					print(f"Received WRITE for block {block_num}, {len(data)} bytes")

				elif opcode == READ:
					handle_read()
					print(f"Received READ for block {block_num}")

				elif opcode == INFO:
					print(f"Received INFO for block {block_num}")

				else:
					print("Unknown opcode")
				
