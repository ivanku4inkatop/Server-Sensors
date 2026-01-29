import threading
import time
import socket
from sensors import ThermoNode, WindSense, RainDetect, AirQualityBox
import message


class SystemController:
    def __init__(self):
        self.running = True
        self.auto_mode = False
        self.interval = 10
        self.sensor_manager = None
        self.connect_manager()
        self.run_mode()

    def connect_manager(self):
        ip_adr = input("Input Server's IP Address: ").strip() or "127.0.0.1"
        port = int(input("Input Server's Port: ") or 5000)

        self.sensor_manager = SensorManager((ip_adr, port))
        self.sensor_manager.verify_connection()

        sensors = [
            ThermoNode(self.sensor_manager),            WindSense(self.sensor_manager),
            RainDetect(self.sensor_manager),
            AirQualityBox(self.sensor_manager)
        ]

        for sensor in sensors:
            sensor.registration()
            time.sleep(0.5)

    def auto_send_loop(self):
        while self.running:
            if self.auto_mode and self.sensor_manager.sensors_dict:
                for token in self.sensor_manager.sensors_dict.keys():
                    sensor = self.sensor_manager.sensors_dict[token]
                    if not sensor.is_block:
                        sensor.send_data_message()
            time.sleep(self.interval)

    def sensors_info(self):
        if not self.sensor_manager.sensors_dict:
            print("No sensors registered")
            return

        for i, sensor in enumerate(self.sensor_manager.sensors_dict.values(), start=1):
            print(f"{i}. Sensor {sensor.token} (ID: {sensor.sensor_id}, Low_battery: {sensor.low_battery})")


    def send_manual_data(self):
        self.sensors_info()
        num = int(input("Choose Sensor's Number: "))
        low_mes = input("Write \"l\" to Send Low Battery Message:")
        type_m = "low" if low_mes == "l" else "data"
        token = self.sensor_manager.token_list[num - 1]
        if token in self.sensor_manager.sensors_dict:
            sensor = self.sensor_manager.sensors_dict[token]
            print(f"Token ID: {sensor.sensor_id}")
            data = []
            for value in sensor.data:
                data.append(input(f"{value} ({message.DATA_MIN[value]} - {message.DATA_MAX[value]}):"))
            if type_m == "data":
                sensor.send_data_message(values=dict(zip(sensor.data, data)))
            elif type_m == "low":
                sensor.send_low_battery_message(values=dict(zip(sensor.data, data)))
        else:
            print("Invalid token")

    def manual_send_loop(self, command):
        match command:
            case "block":
                self.sensors_info()
                num = int(input("Choose Sensor's Number: "))
                token = self.sensor_manager.token_list[num - 1]
                if token in self.sensor_manager.sensors_dict:
                    self.sensor_manager.sensors_dict[token].is_block = True
                    print(f"Sensor {token} blocked")
                else:
                    print("Invalid token")
                return False
            case "info":
                self.sensors_info()
                return False
            case "send":
                self.sensors_info()
                num = int(input("Choose Sensor's Number: "))
                token = self.sensor_manager.token_list[num - 1]
                if token in self.sensor_manager.sensors_dict:
                    self.sensor_manager.sensors_dict[token].send_data_message()
                else:
                    print("Invalid token")
                return False
            case "sendm":
                was_auto = False
                if self.auto_mode:
                    self.auto_mode = False
                    was_auto = True
                self.send_manual_data()
                self.auto_mode = was_auto
                return False
            case "sendr":
                self.sensors_info()
                num = int(input("Choose Sensor's Number: "))
                token = self.sensor_manager.token_list[num - 1]
                if token in self.sensor_manager.sensors_dict:
                    self.sensor_manager.sensors_dict[token].send_data_message(checksum=99999)
                else:
                    print("Invalid token")
                return False
            case "quit":
                print("Stopping program...")
                self.running = False
                self.sensor_manager.quit()
                return True
            case "add":
                id_sensor = input("Input ID:")
                self.sensor_manager.create_sensor(id_sensor)
                return False
            case "a":
                self.auto_mode = True
                print("Auto-mode is on")
                return True
            case _:
                print("Unknown command")
                return False

    def run_mode(self):
        print("Manual mode is active. Type 'a' to switch to auto mode.")
        print("Available commands: info, send, sendm, sendr, block, add, quit, a")
        threading.Thread(target=self.auto_send_loop, daemon=True).start()

        while self.running:
            command = input("Enter command: ").strip().lower()
            if command == "m":
                self.auto_mode = False
                print("Auto-mode is off")
            else:
                self.manual_send_loop(command)


class SensorManager:
    def __init__(self, server_adr):
        self.server_adr = server_adr
        self.sensors_dict = {}
        self.token_list = []
        self.running = True
        self.manager_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.manager_socket.bind(('0.0.0.0', 0))

    def start_ping(self):
        threading.Thread(target=self.ping_sensors, daemon=True).start()

    def ping_sensors(self):
        while self.running:
            try:
                self.manager_socket.settimeout(1.0)
                data_bit, adr = self.manager_socket.recvfrom(1024)
                data = message.decode_server_message(data_bit)
                if data["message"] == 3:
                    token = int(data["token"])
                    if token in self.sensors_dict:
                        self.sensors_dict[token].respond(adr)
            except socket.timeout:
                continue
            except OSError:
                break
            except Exception as e:
                print(f"Error in ping: {e}")

    def verify_connection(self):
        self.manager_socket.sendto(b"\x01" ,self.server_adr)
        print("Ready to Connect...")

        mes, adr = self.manager_socket.recvfrom(1024)
        if mes == b"\x02":
            self.manager_socket.sendto(b"\x03", self.server_adr)
            print("Successfully Connected")

        self.start_ping()

    def create_sensor(self, sensor_id):
        sensor = None
        match sensor_id:
            case "thermo":
                sensor = ThermoNode(self)
            case "wind":
                sensor = WindSense(self)
            case "rain":
                sensor = RainDetect(self)
            case "air":
                sensor = AirQualityBox(self)
            case _:
                print(f"Unknown sensor type: {sensor_id}")
                return

        if sensor:
            sensor.registration()

    def quit(self):
        self.running = False
        time.sleep(1)
        self.manager_socket.sendto(b"\x01",self.server_adr)
        mes, adr = self.manager_socket.recvfrom(1024)
        if mes == b"\x02":
            print("Ready to End...")
            for sensor in self.sensors_dict.values():
                sensor.quit()
            self.manager_socket.sendto(b"\x03", self.server_adr)
            mes, adr = self.manager_socket.recvfrom(1024)
            if mes == b"\x04":
                self.manager_socket.close()
                print("Sensors Stopped!!!")


if __name__ == "__main__":
    mod_manager = SystemController()