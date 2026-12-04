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

def get_block_data(block_num):
	if not os.path.exists(index_path):
		return None

	latest = None
	with open(index_path, "rb") as f:
		for line in f:
			entry = json.loads(line)
			if entry.get("block_num") == block_num:
				latest = entry

	if latest is None:
		return None

	with open(data_path, "rb") as f:
		f.seek(latest["offset"])
		compressed_data = f.read(latest["length"])
	return zlib.decompress(compressed_data)[:4096].ljust(4096, b'\0')

def handle_read(conn, block_num, request_id):
	data = get_block_data(block_num)
	if data is None:
		response = HEADER.pack(
			MAGIC,
			VERSION,
			READ_RESP,
			request_id,
			block_num,
			0,
			INVALID_BLOCK
		)
		conn.sendall(response)
		return

	response = HEADER.pack(
		MAGIC,       # Protocol identifier
		VERSION,     # Protocol version
		READ_RESP,   # Message type
		request_id,  # Request ID
		block_num,   # Block number
		len(data),   # Payload length
		OK           # Status
	)
	conn.sendall(response)
	conn.sendall(data)

def store_block(block_num, data):
	compressed_data = zlib.compress(data)
	with open(data_path, "ab") as f:
		offset = f.tell()
		f.write(compressed_data)

	writes = 0
	if os.path.exists(index_path):
		with open(index_path, "rb") as f:
			for line in f:
				entry = json.loads(line)
				if entry.get("block_num") == block_num:
					writes = entry["writes"]

	entry = {
		"block_num": block_num,
		"offset": offset,
		"length": len(compressed_data),
		"writes": writes + 1
	}

	with open(index_path, "ab") as f:
		f.write(json.dumps(entry).encode() + b"\n")

def handle_write(conn, block_num, data, request_id):
	store_block(block_num, data)
	response = HEADER.pack(
		MAGIC,       # Protocol identifier
		VERSION,     # Protocol version
		WRITE_RESP,  # Message type
		request_id,  # Request ID
		block_num,   # Block number
		0,           # Payload length
		OK           # Status
	)
	conn.sendall(response)

def handle_info(conn, block_num, request_id):
	latest = None
	if os.path.exists(index_path):
		with open(index_path, "rb") as f:
			for line in f:
				entry = json.loads(line)
				if entry.get("block_num") == block_num:
					latest = entry

	if latest is None:
		status = INVALID_BLOCK
		payload = f"block {block_num}: not written".encode()
	else:
		size = latest["length"]
		ratio = size / 4096 * 100
		payload = (
			f"block {block_num}: written, offset={latest['offset']}, "
			f"size={size} bytes, ratio={ratio:.1f}%, writes={latest['writes']}"
		).encode()
		status = OK

	response = HEADER.pack(
		MAGIC,
		VERSION,
		INFO_RESP,
		request_id,
		block_num,
		len(payload),
		status
	)
	conn.sendall(response)
	conn.sendall(payload)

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
					data = recvall(conn, payload_len)
					handle_write(conn, block_num, data, request_id)
					print(f"Received WRITE for block {block_num}, {len(data)} bytes")

				elif opcode == READ:
					handle_read(conn, block_num, request_id)
					print(f"Received READ for block {block_num}")

				elif opcode == INFO:
					handle_info(conn, block_num, request_id)
					print(f"Received INFO for block {block_num}")
				else:
					print("Unknown opcode")
				
