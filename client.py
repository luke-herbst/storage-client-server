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

def handle_read(conn):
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

def handle_info(conn):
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
			prompt = input("zdisk> ").split(maxsplit=2)
			block = int(prompt[1])

			if prompt[0].lower() == 'read':
				opcode = READ
			elif prompt[0].lower() == 'write':
				opcode = WRITE
				data = prompt[2].encode()
				data = data.ljust(4096, b'\0')
			elif prompt[0].lower() == 'info':
				opcode = INFO
			else:
				print("Error: invalid command")
				continue
			
			header = HEADER.pack(
				MAGIC,       # Protocol identifier
				VERSION,     # Protocol version
				opcode,       # Message type
				request_id,           # Request ID
				block,           # Block number
				0 if opcode == INFO else 4096,  # Payload length
				OK           # Status
			)

			s.sendall(header)
			if opcode == WRITE: 
				s.sendall(data)
				recvall(s, HEADER.size)
			elif opcode == READ:
				handle_read(s)
			elif opcode == INFO:
				handle_info(s)
