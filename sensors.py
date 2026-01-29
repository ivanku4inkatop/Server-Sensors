import time
import random
import socket
from message import SensorMessage
import message


class Sensor:
    def __init__(self, sensor_manager):
        self.sensor_id = None
        self.token = None
        self.data = None
        self.low_battery = False
        self.is_block = False
        self.block_message_count = 0
        self.timestamp = int(time.time())
        self.sensor_adr = sensor_manager.server_adr
        self.sensor_manager = sensor_manager
        self.sensor_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sensor_socket.bind(('0.0.0.0', 0))

    def registration(self):
        self.send_registration_message()
        try:
            self.sensor_socket.settimeout(5.0)
            data_bit, adr = self.sensor_socket.recvfrom(1024)
            data = message.decode_server_message(data_bit)
            if data["message"] == 1:
                self.token = data["token"]
                self.sensor_manager.sensors_dict[self.token] = self
                self.sensor_manager.token_list.append(self.token)
                print(f"Sensor {self.sensor_id} registered with token {self.token}")
            else:
                print("Registration Error")
        except socket.timeout:
            print("Registration timeout - server not responding")

    def update_timestamp(self):
        self.timestamp = int(time.time())

    def generate_data(self):
        return {}

    def send_message(self, mes):
        self.sensor_socket.sendto(mes.encode_message(), self.sensor_adr)


    def send_data_message(self, values=None, checksum=None, text="data"):
        if self.token is None:
            print("Sensor not registered")
            return

        mes = SensorMessage(text, self, data=values, checksum=checksum)
        self.sensor_socket.settimeout(5.0)

        while True:
            try:
                self.send_message(mes)
                received_message_bit, adr = self.sensor_socket.recvfrom(1024)
                data = message.decode_server_message(received_message_bit)

                if data["message"] == 1:
                    print(f"{self.sensor_id} {self.token}: Data Successfully Received by server")
                    break
                elif data["message"] == 2:
                    print(f"{self.sensor_id} {self.token}: Checksum Error, resending...")
                    mes.checksum = None
                    time.sleep(1)
                    continue
                else:
                    print(f"{self.sensor_id} {self.token}: Unexpected response: {data['message']}")
                    time.sleep(1)
                    break

            except socket.timeout:
                print(f"{self.sensor_id} {self.token}: No response, resending...")
                time.sleep(1)
                continue

    def send_registration_message(self):
        mes = SensorMessage("reg", self)
        self.send_message(mes)

    def send_low_battery_message(self, values=None):
        self.send_data_message(values=values, text="low")
        self.low_battery = True

    def respond(self, adr):
        if self.is_block and self.block_message_count < 3:
            self.block_message_count += 1
            print(f"Sensor {self.token}: Fake No Respond")
        else:
            response_mes = SensorMessage("res", self)
            self.sensor_socket.sendto(response_mes.encode_message(), adr)
            self.is_block = False
            self.block_message_count = 0

    def quit(self):
        self.sensor_socket.close()


class ThermoNode(Sensor):
    def __init__(self, sensor_manager):
        super().__init__(sensor_manager)
        self.sensor_id = "thermo"
        self.data = ["temperature", "humidity", "dew_point", "pressure"]

    def generate_data(self):
        return {
            self.data[0]: round(random.uniform(message.DATA_MIN[self.data[0]], message.DATA_MAX[self.data[0]]), 1),
            self.data[1]: round(random.uniform(message.DATA_MIN[self.data[1]], message.DATA_MAX[self.data[1]]), 1),
            self.data[2]: round(random.uniform(message.DATA_MIN[self.data[2]], message.DATA_MAX[self.data[2]]), 1),
            self.data[3]: round(random.uniform(message.DATA_MIN[self.data[3]], message.DATA_MAX[self.data[3]]), 2)
        }


class WindSense(Sensor):
    def __init__(self, sensor_manager):
        super().__init__(sensor_manager)
        self.sensor_id = "wind"
        self.data = ["speed", "gust", "direction", "turbulence"]

    def generate_data(self):
        return {
            self.data[0]: round(random.uniform(message.DATA_MIN[self.data[0]], message.DATA_MAX[self.data[0]]), 1),
            self.data[1]: round(random.uniform(message.DATA_MIN[self.data[1]], message.DATA_MAX[self.data[1]]), 1),
            self.data[2]: random.uniform(message.DATA_MIN[self.data[2]], message.DATA_MAX[self.data[2]]),
            self.data[3]: round(random.uniform(message.DATA_MIN[self.data[3]], message.DATA_MAX[self.data[3]]), 1)

        }


class RainDetect(Sensor):
    def __init__(self, sensor_manager):
        super().__init__(sensor_manager)
        self.sensor_id = "rain"
        self.data = ["rainfall", "soil_moisture", "flood_risk", "rain_duration"]

    def generate_data(self):
        return {
            self.data[0]: round(random.uniform(message.DATA_MIN[self.data[0]], message.DATA_MAX[self.data[0]]), 1),
            self.data[1]: round(random.uniform(message.DATA_MIN[self.data[1]], message.DATA_MAX[self.data[1]]), 1),
            self.data[2]: random.uniform(message.DATA_MIN[self.data[2]], message.DATA_MAX[self.data[2]]),
            self.data[3]: random.uniform(message.DATA_MIN[self.data[3]], message.DATA_MAX[self.data[3]]),
        }


class AirQualityBox(Sensor):
    def __init__(self, sensor_manager):
        super().__init__(sensor_manager)
        self.sensor_id = "air"
        self.data = ["co2", "ozone", "air_quality_index"]

    def generate_data(self):
        return {
            self.data[0]: random.uniform(message.DATA_MIN[self.data[0]], message.DATA_MAX[self.data[0]]),
            self.data[1]: round(random.uniform(message.DATA_MIN[self.data[1]], message.DATA_MAX[self.data[1]]), 1),
            self.data[2]: random.uniform(message.DATA_MIN[self.data[2]], message.DATA_MAX[self.data[2]]),
        }
