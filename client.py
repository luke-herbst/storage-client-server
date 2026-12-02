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

def recvall(sock, n):
    data = b""

    while len(data) < n:
        chunk = sock.recv(n - len(data))

        if not chunk:
            raise ConnectionError("Connection closed")

        data += chunk

    return data

def handle_write(conn, prompt, request_id):
	parts = prompt.split(maxsplit=1)
	if len(parts) != 2:
		print("Error: invalid WRITE command format")
		return

	block = int(parts[0])
	data = parts[1].encode()
	data = data.ljust(4096, b'\0')

	header = HEADER.pack(
					MAGIC,       # Protocol identifier
					VERSION,     # Protocol version
					WRITE,       # Message type
					request_id,           # Request ID
					block,           # Block number
					0 if opcode == INFO else 4096,  # Payload length
					OK           # Status
				)

	s.sendall(header)
	s.sendall(data)

	response_header = recvall(conn, HEADER.size)
	magic, version, opcode, request_id, block_num, payload_len, status = HEADER.unpack(response_header)

	if magic != MAGIC or version != VERSION:
		raise ConnectionError("Invalid WRITE response header")
	if opcode != WRITE_RESP:
		raise ConnectionError("Unexpected response opcode")
	if status != OK:
		raise ConnectionError(f"WRITE failed with status {status}")

	print(f"Received WRITE response for request ID {request_id} with status {status}")

def handle_read(conn, prompt, request_id):
	try:
		block = int(prompt)
	except ValueError:
		print("Error: invalid READ command format")
		return

	header = HEADER.pack(
		MAGIC,       # Protocol identifier
		VERSION,     # Protocol version
		READ,        # Message type
		request_id,  # Request ID
		block,       # Block number
		0,           # Payload length
		OK           # Status
	)
	s.sendall(header)

	response_header = recvall(conn, HEADER.size)
	magic, version, opcode, request_id, block_num, payload_len, status = HEADER.unpack(response_header)

	if magic != MAGIC or version != VERSION:
		raise ConnectionError("Invalid READ response header")
	if opcode != READ_RESP:
		raise ConnectionError("Unexpected response opcode")
	if status != OK:
		raise ConnectionError(f"READ failed with status {status}")

	data = recvall(conn, payload_len)
	data = data.rstrip(b'\0')
	print(f"Received READ response: {data.decode()}")

def handle_info(conn, prompt, request_id):
	try:
		block = int(prompt)
	except ValueError:
		print("Error: invalid INFO command format")
		return

	header = HEADER.pack(
		MAGIC,       # Protocol identifier
		VERSION,     # Protocol version
		INFO,        # Message type
		request_id,  # Request ID
		block,       # Block number
		0,           # Payload length
		OK           # Status
	)
	s.sendall(header)

	response_header = recvall(conn, HEADER.size)
	magic, version, opcode, request_id, block_num, payload_len, status = HEADER.unpack(response_header)

	if magic != MAGIC or version != VERSION:
		raise ConnectionError("Invalid INFO response header")
	if opcode != INFO_RESP:
		raise ConnectionError("Unexpected response opcode")

	payload = recvall(conn, payload_len)
	print(payload.decode())


if '__main__' == __name__:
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
			prompt = input("zdisk> ").split(maxsplit=1)

			if prompt[0].lower() == 'read':
				handle_read(s, prompt[1], request_id)
			elif prompt[0].lower() == 'write':
				handle_write(s, prompt[1], request_id)
			elif prompt[0].lower() == 'info':
				handle_info(s, prompt[1], request_id)
			else:
				print("Error: invalid command")
				continue

