import socket
import argparse

parser = argparse.ArgumentParser()

parser.add_argument("--server")

args = parser.parse_args()

server = args.server.split(":")

HOST = server[0]
PORT = int(server[1])

print(HOST, PORT)

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
	s.connect((HOST, PORT))
	while True:
		message = input("zdisk> ")
		print(message)
		s.sendall(message.encode('utf-8'))
		data = s.recv(1024)

		print(f"Received from server: {data.decode('utf-8')}")
