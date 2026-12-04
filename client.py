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

def validate_response_header(response_header, expected_opcode):
	magic, version, opcode, request_id, block_num, payload_len, status = HEADER.unpack(response_header)

	if magic != MAGIC or version != VERSION:
		raise ConnectionError("Invalid response header")
	if opcode != expected_opcode:
		raise ConnectionError(f"Unexpected response opcode: {opcode}")
	if status != OK:
		raise ConnectionError(f"Operation failed with status {status}")

	return request_id, block_num, payload_len, status

def write_block(conn, block, data, request_id):
	data = data.ljust(4096, b'\0')
	header = HEADER.pack(
		MAGIC,
		VERSION,
		WRITE,
		request_id,
		block,
		len(data),
		OK
	)

	conn.sendall(header)
	conn.sendall(data)

	response_header = recvall(conn, HEADER.size)
	response_request_id, response_block, payload_len, status = validate_response_header(
		response_header,
		WRITE_RESP
	)
	if response_request_id != request_id or response_block != block:
		raise ConnectionError("Mismatched WRITE response")
	return status

def handle_write(conn, prompt, request_id):
	parts = prompt.split(maxsplit=1)
	if len(parts) != 2:
		print("Error: invalid WRITE command format")
		return

	try:
		block = int(parts[0])
	except ValueError:
		print("Error: invalid WRITE command format")
		return

	status = write_block(conn, block, parts[1].encode(), request_id)
	print(f"Received WRITE response for request ID {request_id} with status {status}")

def read_block(conn, block, request_id):
	header = HEADER.pack(
		MAGIC,       # Protocol identifier
		VERSION,     # Protocol version
		READ,        # Message type
		request_id,  # Request ID
		block,       # Block number
		0,           # Payload length
		OK           # Status
	)
	conn.sendall(header)

	response_header = recvall(conn, HEADER.size)
	request_id, block_num, payload_len, status = validate_response_header(response_header, READ_RESP)

	return recvall(conn, payload_len)

def handle_read(conn, prompt, request_id):
	try:
		block = int(prompt)
	except ValueError:
		print("Error: invalid READ command format")
		return

	data = read_block(conn, block, request_id)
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
	conn.sendall(header)

	response_header = recvall(conn, HEADER.size)
	request_id, block_num, payload_len, status = validate_response_header(response_header, INFO_RESP)

	payload = recvall(conn, payload_len)
	print(payload.decode())

def handle_readfile(conn, prompt, request_id):
	try:
		prompt_parts = prompt.split(maxsplit=2)
		if len(prompt_parts) != 3:
			print("Error: invalid READFILE command format")
			return
		block = int(prompt_parts[0])
		bytes_to_read = int(prompt_parts[1])
		filename = prompt_parts[2]
	except ValueError:
		print("Error: invalid READFILE command format")
		return

	if block < 0 or bytes_to_read < 0:
		print("Error: block and byte count must be non-negative")
		return

	block_count = (bytes_to_read + 4095) // 4096
	data = bytearray()
	remaining = bytes_to_read
	for index in range(block_count):
		block_data = read_block(conn, block + index, request_id + index)
		if len(block_data) != 4096:
			raise ConnectionError(f"READ returned {len(block_data)} bytes for block {block + index}")
		data.extend(block_data[:remaining])
		remaining -= min(remaining, len(block_data))

	with open(filename, "wb") as f:
		f.write(data)

	print(f"OK read {bytes_to_read} bytes")
	return block_count

def handle_writefile(conn, prompt, request_id):
	try:
		prompt_parts = prompt.split(maxsplit=1)
		if len(prompt_parts) != 2:
			print("Error: invalid WRITEFILE command format")
			return
		filename = prompt_parts[0]
		block = int(prompt_parts[1])
	except ValueError:
		print("Error: invalid WRITEFILE command format")
		return

	if block < 0:
		print("Error: block must be non-negative")
		return

	with open(filename, "rb") as f:
		data = f.read()

	block_count = (len(data) + 4095) // 4096
	for index in range(block_count):
		chunk = data[index * 4096:(index + 1) * 4096]
		write_block(conn, block + index, chunk, request_id + index)

	if block_count:
		last_block = block + block_count - 1
		print(f"OK wrote {len(data)} bytes to blocks {block}-{last_block}")
	else:
		print("OK wrote 0 bytes")
	return block_count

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
			request_count = 1
			prompt = input("zdisk> ").split(maxsplit=1)

			if prompt[0].lower() == 'read':
				handle_read(s, prompt[1], request_id)
			elif prompt[0].lower() == 'write':
				handle_write(s, prompt[1], request_id)
			elif prompt[0].lower() == 'info':
				handle_info(s, prompt[1], request_id)
			elif prompt[0].lower() == 'readfile':
				request_count = handle_readfile(s, prompt[1], request_id) or 1
			elif prompt[0].lower() == 'writefile':
				request_count = handle_writefile(s, prompt[1], request_id) or 1
			else:
				print("Error: invalid command")
				continue

			request_id += request_count - 1

