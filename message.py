import time
import struct

type_key = {"data": 0, "low": 1, "reg": 2, "res": 3}
id_key = {"thermo": 0, "wind": 1, "rain": 2, "air": 3}

DATA_MIN = {
    "temperature": -50.0,
    "humidity": 0.0,
    "dew_point": -50.0,
    "pressure": 800.0,
    "speed": 0.0,
    "gust": 0.0,
    "direction": 0,
    "turbulence": 0.0,
    "rainfall": 0.0,
    "soil_moisture": 0.0,
    "flood_risk": 0,
    "rain_duration": 0,
    "co2": 300,
    "ozone": 0.0,
    "air_quality_index": 0
}

DATA_MAX = {
    "temperature": 60.0,
    "humidity": 100.0,
    "dew_point": 60.0,
    "pressure": 1100.0,
    "speed": 60.0,
    "gust": 70.0,
    "direction": 359,
    "turbulence": 1.0,
    "rainfall": 500.0,
    "soil_moisture": 100.0,
    "flood_risk": 3,
    "rain_duration": 60,
    "co2": 5000,
    "ozone": 500.0,
    "air_quality_index": 500
}


class SensorMessage:
    def __init__(self, message_type, sensor, data=None, checksum=None):
        self.message_type = message_type
        self.sensor = sensor
        self.sensor_id = None
        self.token = None
        self.low_battery = None
        self.timestamp = None
        self.data = data
        self.encoded_data = None
        self.checksum = checksum
        self.generate_message()

    def generate_message(self):
        self.sensor_id = self.sensor.sensor_id
        self.token = self.sensor.token
        if self.token is None:
            self.token = 0
        self.low_battery = self.sensor.low_battery
        self.timestamp = int(time.time())
        if self.message_type == "data" and self.data is None:
            self.data = self.sensor.generate_data()
        if self.message_type == "low":
            self.low_battery = True

    def encode_start_message(self):
        type_bits = type_key[self.message_type] & 0b11
        sensor_bits = id_key[self.sensor_id] & 0b11
        battery_bit = 1 if self.low_battery else 0

        first_byte = (type_bits << 6) | (sensor_bits << 4) | (battery_bit << 3)

        return struct.pack(
            ">B I I",
            first_byte,
            self.timestamp,
            self.token
        )

    def encode_data_message(self):
        data_bytes = encode_data(self.sensor_id, self.data)
        if self.checksum is None:
            self.checksum = calculate_checksum(data_bytes)

        header = self.encode_start_message()
        checksum_bytes = struct.pack(">I", self.checksum)
        return header + checksum_bytes + data_bytes

    def encode_message(self):
        encoded_message = None
        if self.message_type == "data" or self.message_type == "low":
            encoded_message = self.encode_data_message()
        elif self.message_type == "reg" or self.message_type == "res":
            encoded_message = self.encode_start_message()
        return encoded_message


class ServerMessage:
    def __init__(self, sensor_id, sensor_token, message):
        self.id = sensor_id
        self.token = sensor_token
        self.message = message

    def encode_message(self):
        id_bits = id_key[self.id] & 0b11
        message_bits = self.message & 0b11
        control_byte = (id_bits << 6) | (message_bits << 4)

        return struct.pack(
            ">I B",
            self.token,
            control_byte
        )


def calculate_checksum(data_bytes):
    checksum = 0
    for b in data_bytes:
        checksum ^= b
    return checksum

def encode_data(sensor_id, data):
    match sensor_id:
        case "thermo":
            values = [
                int(float(data["temperature"]) * 10),
                int(float(data["humidity"]) * 10),
                int(float(data["dew_point"]) * 10),
                int((float(data["pressure"]) * 100)) - 80000
            ]
            return struct.pack(">h h h h", *values)
        case "wind":
            values = [
                int(float(data["speed"]) * 10),
                int(float(data["gust"]) * 10),
                int(data["direction"]),
                int(float(data["turbulence"]) * 10)
            ]
            return struct.pack(">h h h B", *values)
        case "rain":
            values = [
                int(float(data["rainfall"]) * 10),
                int(float(data["soil_moisture"]) * 10),
                int(data["flood_risk"]),
                int(data["rain_duration"])
            ]
            return struct.pack(">h h B B", *values)
        case "air":
            values = [
                int(data["co2"]),
                int(float(data["ozone"]) * 10),
                int(data["air_quality_index"])
            ]
            return struct.pack(">h h h", *values)
        case _:
            return b''


def decode_sensor_message(message_bit):
    message = {}
    data = {}
    header = message_bit[:9]
    first_byte, message["timestamp"], message["token"] = struct.unpack(">B I I", header)
    type_bits = (first_byte >> 6) & 0b11
    sensor_bits = (first_byte >> 4) & 0b11
    battery_bit = (first_byte >> 3) & 0b1

    message["type"] = [k for k, v in type_key.items() if v == type_bits][0]
    message["sensor_id"] = [k for k, v in id_key.items() if v == sensor_bits][0]
    message["low"] = bool(battery_bit)

    if message["token"] == 0:
        message["token"] = None

    if message["type"] == "low" or message["type"] == "data":
        message["checksum"] = struct.unpack_from(">I", message_bit, 9)[0]
        byte_offset = 13
        match message["sensor_id"]:
            case "thermo":
                data["temperature"] = float(struct.unpack_from(">h", message_bit, byte_offset)[0]) / 10
                data["humidity"] = float(struct.unpack_from(">h", message_bit, byte_offset + 2)[0]) / 10
                data["dew_point"] = float(struct.unpack_from(">h", message_bit, byte_offset + 4)[0]) / 10
                pressure_raw = struct.unpack_from(">h", message_bit, byte_offset + 6)[0]
                data["pressure"] = round((pressure_raw + 80000) / 100, 2)
            case "wind":
                data["speed"] = float(struct.unpack_from(">h", message_bit, byte_offset)[0]) / 10
                data["gust"] = float(struct.unpack_from(">h", message_bit, byte_offset + 2)[0]) / 10
                data["direction"] = struct.unpack_from(">h", message_bit, byte_offset + 4)[0]
                data["turbulence"] = float(struct.unpack_from(">B", message_bit, byte_offset + 6)[0]) / 10
            case "rain":
                data["rainfall"] = float(struct.unpack_from(">h", message_bit, byte_offset)[0]) / 10
                data["soil_moisture"] = float(struct.unpack_from(">h", message_bit, byte_offset + 2)[0]) / 10
                data["flood_risk"] = struct.unpack_from(">B", message_bit, byte_offset + 4)[0]
                data["rain_duration"] = struct.unpack_from(">B", message_bit, byte_offset + 5)[0]
            case "air":
                data["co2"] = struct.unpack_from(">h", message_bit, byte_offset)[0]
                data["ozone"] = float(struct.unpack_from(">h", message_bit, byte_offset + 2)[0]) / 10
                data["air_quality_index"] = struct.unpack_from(">h", message_bit, byte_offset + 4)[0]
            case _:
                data = None
    return message, data


def decode_server_message(message_bit):
    message = {}
    token, control_byte = struct.unpack(">I B", message_bit)
    id_bits = (control_byte >> 6) & 0b11
    message_bits = (control_byte >> 4) & 0b11
    message["token"] = token
    message["sensor_id"] = [k for k, v in id_key.items() if v == id_bits][0]
    message["message"] = message_bits

    return message