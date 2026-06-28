import socket
import threading


class LoadBalancer:
    def __init__(self, host='127.0.0.1', port=8081):
        self.host = host
        self.port = port
        self.servers = [
            ('127.0.0.1', 5555),
            ('127.0.0.1', 5556),
            ('127.0.0.1', 5557)
        ]
        self.current = 0
        self.lock = threading.Lock()

    def get_next_server(self):
        with self.lock:
            server = self.servers[self.current]
            self.current = (self.current + 1) % len(self.servers)
            print(f"Load Balancer: Prosleđujem na {server}")
            return server

    def handle_client(self, client_socket, client_addr):
        server_host, server_port = self.get_next_server()
        print(f"Klijent {client_addr} -> Server {server_host}:{server_port}")

        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.settimeout(5)
            server_socket.connect((server_host, server_port))

            while True:
                data = client_socket.recv(4096)
                if not data:
                    print(f"Klijent {client_addr} prekinuo vezu")
                    break

                server_socket.send(data)
                response = server_socket.recv(4096)
                if not response:
                    print(f"Server {server_host}:{server_port} prekinuo vezu")
                    break

                client_socket.send(response)

        except socket.timeout:
            print(f"Timeout pri komunikaciji sa serverom {server_host}:{server_port}")
            client_socket.send(b"ERROR: Server ne odgovara")
        except ConnectionRefusedError:
            print(f"Server {server_host}:{server_port} nije dostupan!")
            client_socket.send(b"ERROR: Server nije dostupan")
        except Exception as e:
            print(f"Greška: {e}")
        finally:
            client_socket.close()
            server_socket.close()
            print(f"Konekcija sa {client_addr} zatvorena")

    def start(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((self.host, self.port))
        s.listen(10)

        print(f"\nLOAD BALANCER na {self.host}:{self.port}")
        print(f"Serveri: {self.servers}")
        print("Čeka se klijent...")

        while True:
            client_socket, addr = s.accept()
            print(f"Novi klijent: {addr}")
            threading.Thread(target=self.handle_client, args=(client_socket, addr), daemon=True).start()


if __name__ == "__main__":
    LoadBalancer().start()