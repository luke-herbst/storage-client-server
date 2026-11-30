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

print(HOST, PORT)

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
	s.connect((HOST, PORT))
	request_id = 0

	while True:
		request_id += 1
		prompt = input("zdisk> ").split(maxsplit=2)
		block = int(prompt[1])

		if prompt[0].lower() == 'read':
			header = HEADER.pack(
				MAGIC,       # Protocol identifier
				VERSION,     # Protocol version
				READ,       # Message type
				request_id,           # Request ID
				block,           # Block number
				4096,        # Payload length
				OK           # Status
			)
			print('reading...')
		elif prompt[0].lower() == 'write':
			header = HEADER.pack(
				MAGIC,       # Protocol identifier
				VERSION,     # Protocol version
				READ,       # Message type
				request_id,           # Request ID
				block,           # Block number
				4096,        # Payload length
				OK           # Status
			)
			data = prompt[2].encode()

			data = data.ljust(4096, b'\0')
			print('writing')
		elif prompt[0].lower() == 'info':
			header = HEADER.pack(
				MAGIC,       # Protocol identifier
				VERSION,     # Protocol version
				INFO,       # Message type
				request_id,           # Request ID
				block,           # Block number
				4096,        # Payload length
				OK           # Status
			)
			print('info...') 
		else:
			print("Error: invalid command")


		s.sendall(header)
		data = s.recv(1024)

		print(f"Received from server: {data.decode('utf-8')}")
