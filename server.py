import socket

HOST = '127.0.0.1'
PORT = 65432

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
	s.bind((HOST, PORT))
	s.listen()
	print(f"server listening on {HOST}:{PORT}...")

	conn, addr = s.accept()
	with conn:
		print(f"Connected by {addr}")

		while True:
			data = conn.recv(1024)

			if not data:
				break
			print(f"Received from client: {data.decode('utf-8')}")
			request = data.decode('utf-8').split(maxsplit = 2)
			conn.sendall(b"Message received by server!")
			
			if request[0].lower() == 'read':
				print('reading...')
				handle_read()
			elif request[0].lower() == 'write':
				print('writing')
				handle_write()
			elif request[0].lower() == 'info':
				print('info...') 
				handle_info()
			else:
				print("Error: invalid command")


def handle_read():
	return

def handle_write():
	return

def handle_info():
	return
