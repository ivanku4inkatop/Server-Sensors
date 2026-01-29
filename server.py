import socket
import threading
import time
import random
from dataclasses import dataclass, field
from message import  ServerMessage
import message


@dataclass
class RegisteredSensor:
    token: int
    sensor_id: str
    low_battery: bool
    ignore: bool = False
    last_message_time: float = field(default_factory=time.time)
    inactive_time: float = field(default_factory=time.time)
    status: str = "Active"
    ignore_message_count: int = 0
    disconnect_attempts: int = 0

    def update_time(self):
        self.last_message_time = time.time()

    def update_inactive_time(self):
        self.inactive_time = time.time()


class Server:
    def __init__(self):
        self.ip = None
        self.port = None
        self.token_list = []
        self.devices_dict = {}
        self.next_token = 0
        self.manager_adr = None
        self.running = True
        self.server_socket = None
        self.counter = 0

    def generate_token(self):
        return random.getrandbits(32)

    def verify_connection(self):
        self.ip = input("Input Server's IP Address: ").strip() or "127.0.0.1"
        self.port = int(input("Input Server's Port: ") or 5000)

        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.server_socket.bind((self.ip, self.port))

        print(f"Server listening on {self.ip}:{self.port}")
        print("Server is waiting to connect...")

        mes, adr = self.server_socket.recvfrom(1024)
        if mes == b"\x01":
            self.manager_adr = adr
            self.server_socket.sendto(b"\x02",self.manager_adr)
            print("Connecting...")
            mes_2, adr = self.server_socket.recvfrom(1024)
            if mes_2== b"\x03":
                print(f"Successfully Connected to {self.manager_adr}")
                server.input_controller()

    def verify_sensor(self, token, sensor_id):
        try:
            ping_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            ping_socket.settimeout(1.0)

            mes = ServerMessage(sensor_id, token, 3)
            ping_socket.sendto(mes.encode_message(), self.manager_adr)

            received_message_bit, adr = ping_socket.recvfrom(1024)
            received_message, empty_data = message.decode_sensor_message(received_message_bit)
            if received_message["type"] == "res" and received_message["token"] == token:
                print(f"Sensor {received_message['token']} is Active")
                if self.devices_dict[token].disconnect_attempts > 0:
                    print(f"INFO: {self.devices_dict[token].sensor_id}: RECONNECTED!")
                self.devices_dict[token].status = "Active"
                self.devices_dict[token].update_time()
                self.devices_dict[token].disconnect_attempts = 0
            else:
                print(f"{received_message}")
            ping_socket.close()
        except (socket.timeout, OSError) as e:
            print(f"Sensor {token} did NOT respond in 1 second: {e}")
            self.devices_dict[token].status = "Inactive"
            self.devices_dict[token].update_inactive_time()
            self.devices_dict[token].disconnect_attempts += 1
            if self.devices_dict[token].disconnect_attempts == 1:
                print(f"WARNING: {self.devices_dict[token].sensor_id}: DISCONNECTED!")

    def sensor_verify_controller(self):
        def verify_loop():
            while self.running:
                time_now = time.time()
                for sensor in self.devices_dict.values():
                    if time_now - sensor.last_message_time >= 15.0:
                        if sensor.status == "Active":
                            self.verify_sensor(sensor.token, sensor.sensor_id)
                        if sensor.status == "Inactive" and time_now - sensor.inactive_time >= 5.0:
                            if sensor.disconnect_attempts < 10:
                                self.verify_sensor(sensor.token, sensor.sensor_id)
                time.sleep(1)

        threading.Thread(target=verify_loop, daemon=True).start()

    def add_sensor(self, data, adr):
        token = self.generate_token()
        self.token_list.append(token)
        server_mes = ServerMessage(data["sensor_id"], token, 1)
        self.server_socket.sendto(server_mes.encode_message(), adr)
        self.devices_dict[token] = RegisteredSensor(
            token=token,
            low_battery=False,
            sensor_id=data["sensor_id"]
        )
        print(f"INFO:{data['sensor_id']} REGISTERED at {self.format_time(data['timestamp'])}")

    def registrate_sensor(self, data, adr):
        is_exist = False
        if data["token"] is not None:
            server_mes = ServerMessage(data["sensor_id"], data["token"], 0)
            self.server_socket.sendto(server_mes.encode_message(), adr)
        else:
            for item in self.devices_dict.values():
                if item.sensor_id == data["sensor_id"]:
                    is_exist = True
            if is_exist:
                server_mes = ServerMessage(data["sensor_id"], data["token"], 0)
                self.server_socket.sendto(server_mes.encode_message(), adr)
            else:
               self.add_sensor(data, adr)

    def format_time(self, timestamp):
        return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(int(timestamp)))

    def print_data(self, data):
        info = ", ".join(
            f"{key.capitalize().replace('_', ' ')}: {value}"
            for key, value in data.items()
        )
        print(info)

    def check_values(self, mes, data, data_bytes):
        calculated_checksum = message.calculate_checksum(data_bytes[13:])

        if mes["checksum"] != calculated_checksum:
            print(f"INFO: {mes['sensor_id']} CORRUPTED DATA at {self.format_time(mes['timestamp'])}. REQUESTING DATA")
            return False
        else:
            print(f"{self.format_time(mes['timestamp'])} - {mes['sensor_id']}")
            self.print_data(data)
            self.devices_dict[mes["token"]].update_time()
            return True


    def get_values(self, mes, data, adr, data_bytes):
        if mes["token"] is None:
            server_mes = ServerMessage(mes["sensor_id"], mes["token"], 0)
            self.server_socket.sendto(server_mes.encode_message(), adr)
        else:
            token = int(mes["token"])
            if self.devices_dict[token].ignore:
                self.devices_dict[token].ignore_message_count -= 1
                print("Fake Data Unreceived")
                if self.devices_dict[token].ignore_message_count == 0:
                    self.devices_dict[token].ignore = False
            else:
                if token not in self.devices_dict:
                    server_mes = ServerMessage(mes["sensor_id"], mes["token"], 0)
                    self.server_socket.sendto(server_mes.encode_message(), adr)
                else:
                    if not self.check_values(mes, data, data_bytes):
                        server_mes = ServerMessage(mes["sensor_id"], mes["token"], 2)
                        self.server_socket.sendto(server_mes.encode_message(), adr)
                    else:
                        server_mes = ServerMessage(mes["sensor_id"], mes["token"], 1)
                        self.server_socket.sendto(server_mes.encode_message(), adr)

    def set_low_battery(self, mes, data, adr, data_bytes):
        self.get_values(mes, data, adr, data_bytes)
        self.devices_dict[mes["token"]].low_battery = True
        print(f"{self.format_time(mes['timestamp'])} - WARNING: LOW BATTERY {mes['sensor_id']}")

    def receive_data(self):
        try:
            self.server_socket.settimeout(1.0)
            data_bytes, adr = self.server_socket.recvfrom(1024)
            if data_bytes == b"\x01":
                self.quit(adr)
            else:
                mes, data = message.decode_sensor_message(data_bytes)

                match mes["type"]:
                    case "reg":
                        self.registrate_sensor(mes, adr)
                    case "data":
                        self.get_values(mes, data, adr, data_bytes)
                        if mes['sensor_id'] == "thermo" or mes['sensor_id'] == "air":
                            self.counter += len(data_bytes)
                            print(f"Byte Counter: {self.counter}")
                    case "low":
                        self.set_low_battery(mes, data, adr, data_bytes)
                        if mes['sensor_id'] == "thermo" or mes['sensor_id'] == "air":
                            self.counter += len(data_bytes)
                            print(f"Byte Counter: {self.counter}")
                    case "res":
                        return
        except socket.timeout:
            pass
        except ConnectionResetError:
            print("Warning: UDP packet was reset by remote host")
        except Exception as e:
            print(f"Error receiving data: {e}")

    def input_controller(self):
        def input_loop():
            while self.running:
                command = input()
                if command == "i":
                    for i, sensor in enumerate(self.devices_dict.values(), start=1):
                        print(f"{i}. Sensor {sensor.token} (ID: {sensor.sensor_id})")
                    num = int(input("Enter Sensor Number to Ignore: "))
                    token = self.token_list[num - 1]
                    if token in self.devices_dict:
                        self.devices_dict[token].ignore = True
                        self.devices_dict[token].ignore_message_count = 3
                        print(f"Server Will Ignore Next 3 Messages from Sensor {token}")
                    else:
                        print(f"Invalid token: {token}")
                else:
                    print(f"Invalid command")

        threading.Thread(target=input_loop, daemon=True).start()

    def quit(self, adr):
        print("Stopping Server...")
        self.running = False
        self.server_socket.sendto(b"\x02", adr)
        data_bit, adr = self.server_socket.recvfrom(1024)
        if data_bit == b"\x03":
            print("Ready to End...")
            self.server_socket.sendto(b"\x04", adr)
            self.server_socket.close()
            print("Server Stopped!")


if __name__ == "__main__":
    server = Server()
    server.verify_connection()
    server.sensor_verify_controller()

    while server.running:
        server.receive_data()