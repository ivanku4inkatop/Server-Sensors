sensors_proto = Proto("Sensors", "Sensors IoT Protocol")

local f_header_byte = ProtoField.uint8("sensors.header", "Header Byte", base.HEX)
local f_type = ProtoField.uint8("sensors.type", "Message Type", base.DEC, {
    [0] = "Data",
    [1] = "Low Battery",
    [2] = "Registration",
    [3] = "Response"
}, 0xC0)

local f_sensor_id = ProtoField.uint8("sensors.sensor_id", "Sensor ID", base.DEC, {
    [0] = "ThermoNode",
    [1] = "WindSense",
    [2] = "RainDetect",
    [3] = "AirQualityBox"
}, 0x30)

local f_low_battery = ProtoField.uint8("sensors.low_battery", "Low Battery", base.DEC, {
    [0] = "Normal",
    [1] = "LOW"
}, 0x08)

local f_reserved = ProtoField.uint8("sensors.reserved", "Reserved", base.HEX, nil, 0x07)
local f_timestamp = ProtoField.uint32("sensors.timestamp", "Timestamp (Unix)", base.DEC)
local f_timestamp_date = ProtoField.absolute_time("sensors.timestamp.date", "Time")
local f_token = ProtoField.uint32("sensors.token", "Token", base.HEX)
local f_checksum = ProtoField.uint32("sensors.checksum", "Checksum (XOR)", base.HEX)

local f_temperature = ProtoField.int16("sensors.temperature", "Temperature", base.DEC)
local f_temperature_real = ProtoField.float("sensors.temperature.real", "Temperature (°C)")
local f_humidity = ProtoField.int16("sensors.humidity", "Humidity", base.DEC)
local f_humidity_real = ProtoField.float("sensors.humidity.real", "Humidity (%)")
local f_dew_point = ProtoField.int16("sensors.dew_point", "Dew Point", base.DEC)
local f_dew_point_real = ProtoField.float("sensors.dew_point.real", "Dew Point (°C)")
local f_pressure = ProtoField.int16("sensors.pressure", "Pressure (offset)", base.DEC)
local f_pressure_real = ProtoField.float("sensors.pressure.real", "Pressure (hPa)")

local f_wind_speed = ProtoField.int16("sensors.wind_speed", "Wind Speed", base.DEC)
local f_wind_speed_real = ProtoField.float("sensors.wind_speed.real", "Wind Speed (m/s)")
local f_wind_gust = ProtoField.int16("sensors.wind_gust", "Wind Gust", base.DEC)
local f_wind_gust_real = ProtoField.float("sensors.wind_gust.real", "Wind Gust (m/s)")
local f_wind_direction = ProtoField.int16("sensors.wind_direction", "Wind Direction (°)", base.DEC)
local f_turbulence = ProtoField.uint8("sensors.turbulence", "Turbulence", base.DEC)
local f_turbulence_real = ProtoField.float("sensors.turbulence.real", "Turbulence Index")

local f_rainfall = ProtoField.int16("sensors.rainfall", "Rainfall", base.DEC)
local f_rainfall_real = ProtoField.float("sensors.rainfall.real", "Rainfall (mm)")
local f_soil_moisture = ProtoField.int16("sensors.soil_moisture", "Soil Moisture", base.DEC)
local f_soil_moisture_real = ProtoField.float("sensors.soil_moisture.real", "Soil Moisture (%)")
local f_flood_risk = ProtoField.uint8("sensors.flood_risk", "Flood Risk", base.DEC, {
    [0] = "None",
    [1] = "Low",
    [2] = "Medium",
    [3] = "High"
})
local f_rain_duration = ProtoField.uint8("sensors.rain_duration", "Rain Duration (min)", base.DEC)

local f_co2 = ProtoField.int16("sensors.co2", "CO2 (ppm)", base.DEC)
local f_ozone = ProtoField.int16("sensors.ozone", "Ozone", base.DEC)
local f_ozone_real = ProtoField.float("sensors.ozone.real", "Ozone (μg/m³)")
local f_aqi = ProtoField.int16("sensors.aqi", "Air Quality Index", base.DEC)

local f_server_token = ProtoField.uint32("sensors.server.token", "Token", base.HEX)
local f_server_control_byte = ProtoField.uint8("sensors.server.control", "Control Byte", base.HEX)
local f_server_sensor_id = ProtoField.uint8("sensors.server.sensor_id", "Sensor ID", base.DEC, {
    [0] = "ThermoNode",
    [1] = "WindSense",
    [2] = "RainDetect",
    [3] = "AirQualityBox"
}, 0xC0)
local f_server_message = ProtoField.uint8("sensors.server.message", "Server Message", base.DEC, {
    [0] = "Invalid Token / Registration Rejected",
    [1] = "ACK / Registration OK",
    [2] = "Checksum Error - Resend",
    [3] = "Ping - Are You Alive?"
}, 0x30)
local f_server_reserved = ProtoField.uint8("sensors.server.reserved", "Reserved", base.HEX, nil, 0x0F)

local f_handshake_type = ProtoField.uint8("sensors.handshake.type", "Handshake Type", base.DEC, {
    [0x01] = "SYN - Manager Hello",
    [0x02] = "SYN-ACK - Server Hello",
    [0x03] = "ACK - Connection Established",
    [0x04] = "FIN - Shutdown Complete"
})

sensors_proto.fields = {
    f_header_byte, f_type, f_sensor_id, f_low_battery, f_reserved,
    f_timestamp, f_timestamp_date, f_token, f_checksum,
    f_temperature, f_temperature_real, f_humidity, f_humidity_real,
    f_dew_point, f_dew_point_real, f_pressure, f_pressure_real,
    f_wind_speed, f_wind_speed_real, f_wind_gust, f_wind_gust_real,
    f_wind_direction, f_turbulence, f_turbulence_real,
    f_rainfall, f_rainfall_real, f_soil_moisture, f_soil_moisture_real,
    f_flood_risk, f_rain_duration,
    f_co2, f_ozone, f_ozone_real, f_aqi,
    f_server_token, f_server_control_byte, f_server_sensor_id,
    f_server_message, f_server_reserved,
    f_handshake_type
}

function sensors_proto.dissector(buffer, pinfo, tree)
    pinfo.cols.protocol = "Sensors"

    local length = buffer:len()
    if length == 0 then return end

    local subtree = tree:add(sensors_proto, buffer(), "Sensors Protocol")

    if length == 1 then
        local handshake_byte = buffer(0, 1):uint()
        local handshake_tree = subtree:add(buffer(), "Handshake Message")
        handshake_tree:add(f_handshake_type, buffer(0, 1))

        local handshake_names = {
            [0x01] = "SYN (Manager → Server)",
            [0x02] = "SYN-ACK (Server → Manager)",
            [0x03] = "ACK (Manager → Server)",
            [0x04] = "FIN (Server → Manager)"
        }

        pinfo.cols.info = handshake_names[handshake_byte] or string.format("Unknown Handshake (0x%02X)", handshake_byte)
        return
    end

    if length == 5 then
        local token = buffer(0, 4):uint()
        local control_byte = buffer(4, 1):uint()
        local sensor_id = bit.rshift(bit.band(control_byte, 0xC0), 6)
        local message = bit.rshift(bit.band(control_byte, 0x30), 4)

        local server_tree = subtree:add(buffer(), "Server Message")
        server_tree:add(f_server_token, buffer(0, 4))

        local control_tree = server_tree:add(f_server_control_byte, buffer(4, 1))
        control_tree:add(f_server_sensor_id, buffer(4, 1))
        control_tree:add(f_server_message, buffer(4, 1))
        control_tree:add(f_server_reserved, buffer(4, 1))

        local sensor_names = {[0] = "ThermoNode", [1] = "WindSense", [2] = "RainDetect", [3] = "AirQualityBox"}
        local msg_names = {
            [0] = "Error",
            [1] = "ACK",
            [2] = "Checksum Error",
            [3] = "Ping"
        }

        pinfo.cols.info = string.format("Server → %s: %s (Token: 0x%08X)",
            sensor_names[sensor_id] or "Unknown",
            msg_names[message] or "Unknown",
            token
        )

        return
    end

    if length < 9 then
        subtree:add_expert_info(PI_MALFORMED, PI_ERROR, "Message too short (minimum 9 bytes)")
        return
    end

    local header_byte = buffer(0, 1):uint()
    local msg_type = bit.rshift(bit.band(header_byte, 0xC0), 6)
    local sensor_id = bit.rshift(bit.band(header_byte, 0x30), 4)
    local low_battery = bit.rshift(bit.band(header_byte, 0x08), 3)

    local header_tree = subtree:add(buffer(0, 9), "Header (9 bytes)")

    local header_byte_tree = header_tree:add(f_header_byte, buffer(0, 1))
    header_byte_tree:add(f_type, buffer(0, 1))
    header_byte_tree:add(f_sensor_id, buffer(0, 1))
    header_byte_tree:add(f_low_battery, buffer(0, 1))
    header_byte_tree:add(f_reserved, buffer(0, 1))

    local timestamp = buffer(1, 4):uint()
    header_tree:add(f_timestamp, buffer(1, 4))
    header_tree:add(f_timestamp_date, NSTime.new(timestamp))

    local token = buffer(5, 4):uint()
    header_tree:add(f_token, buffer(5, 4))

    local type_names = {[0] = "Data", [1] = "Low Battery", [2] = "Registration", [3] = "Response"}
    local sensor_names = {[0] = "ThermoNode", [1] = "WindSense", [2] = "RainDetect", [3] = "AirQualityBox"}

    local info_text = string.format("%s from %s",
        type_names[msg_type] or "Unknown",
        sensor_names[sensor_id] or "Unknown"
    )

    if token ~= 0 then
        info_text = info_text .. string.format(" (Token: 0x%08X)", token)
    else
        info_text = info_text .. " (No Token)"
    end

    if low_battery == 1 then
        info_text = info_text .. " [LOW BATTERY!]"
    end

    pinfo.cols.info = info_text

    if msg_type == 2 then
        if token == 0 then
            subtree:append_text(" [NEW REGISTRATION]")
        else
            subtree:append_text(" [RE-REGISTRATION ATTEMPT]")
        end
        return
    end

    if msg_type == 3 then
        subtree:append_text(" [PING RESPONSE]")
        return
    end

    if (msg_type == 0 or msg_type == 1) and length > 9 then
        if length < 13 then
            subtree:add_expert_info(PI_MALFORMED, PI_ERROR, "Data message too short")
            return
        end

        subtree:add(f_checksum, buffer(9, 4))

        if length < 14 then
            return
        end

        local data_tree = subtree:add(buffer(13), string.format("Sensor Data (%s)", sensor_names[sensor_id] or "Unknown"))

        if sensor_id == 0 then
            if length >= 21 then
                local temp_raw = buffer(13, 2):int()
                local hum_raw = buffer(15, 2):int()
                local dew_raw = buffer(17, 2):int()
                local press_raw = buffer(19, 2):int()

                data_tree:add(f_temperature, buffer(13, 2)):append_text(string.format(" (%.1f °C)", temp_raw / 10.0))
                data_tree:add(f_humidity, buffer(15, 2)):append_text(string.format(" (%.1f %%)", hum_raw / 10.0))
                data_tree:add(f_dew_point, buffer(17, 2)):append_text(string.format(" (%.1f °C)", dew_raw / 10.0))
                data_tree:add(f_pressure, buffer(19, 2)):append_text(string.format(" (%.2f hPa)", (press_raw + 80000) / 100.0))
            end

        elseif sensor_id == 1 then
            if length >= 20 then
                local speed_raw = buffer(13, 2):int()
                local gust_raw = buffer(15, 2):int()
                local dir_raw = buffer(17, 2):int()
                local turb_raw = buffer(19, 1):uint()

                data_tree:add(f_wind_speed, buffer(13, 2)):append_text(string.format(" (%.1f m/s)", speed_raw / 10.0))
                data_tree:add(f_wind_gust, buffer(15, 2)):append_text(string.format(" (%.1f m/s)", gust_raw / 10.0))
                data_tree:add(f_wind_direction, buffer(17, 2))
                data_tree:add(f_turbulence, buffer(19, 1)):append_text(string.format(" (%.1f)", turb_raw / 10.0))
            end

        elseif sensor_id == 2 then
            if length >= 19 then
                local rain_raw = buffer(13, 2):int()
                local soil_raw = buffer(15, 2):int()

                data_tree:add(f_rainfall, buffer(13, 2)):append_text(string.format(" (%.1f mm)", rain_raw / 10.0))
                data_tree:add(f_soil_moisture, buffer(15, 2)):append_text(string.format(" (%.1f %%)", soil_raw / 10.0))
                data_tree:add(f_flood_risk, buffer(17, 1))
                data_tree:add(f_rain_duration, buffer(18, 1))
            end

        elseif sensor_id == 3 then
            if length >= 19 then
                local co2_raw = buffer(13, 2):int()
                local ozone_raw = buffer(15, 2):int()
                local aqi_raw = buffer(17, 2):int()

                data_tree:add(f_co2, buffer(13, 2))
                data_tree:add(f_ozone, buffer(15, 2)):append_text(string.format(" (%.1f μg/m³)", ozone_raw / 10.0))
                data_tree:add(f_aqi, buffer(17, 2))
            end
        end
    end
end

function heuristic_checker(buffer, pinfo, tree)
    local length = buffer:len()

    if length == 1 then
        local byte = buffer(0, 1):uint()
        if byte == 0x01 or byte == 0x02 or byte == 0x03 or byte == 0x04 then
            sensors_proto.dissector(buffer, pinfo, tree)
            return true
        end
    end

    if length == 5 then
        sensors_proto.dissector(buffer, pinfo, tree)
        return true
    end

    if length >= 9 and length <= 21 then
        local header = buffer(0, 1):uint()
        local msg_type = bit.rshift(bit.band(header, 0xC0), 6)
        local sensor_id = bit.rshift(bit.band(header, 0x30), 4)

        if msg_type >= 0 and msg_type <= 3 and sensor_id >= 0 and sensor_id <= 3 then
            sensors_proto.dissector(buffer, pinfo, tree)
            return true
        end
    end

    return false
end

sensors_proto:register_heuristic("udp", heuristic_checker)

local udp_table = DissectorTable.get("udp.port")
udp_table:add(5000, sensors_proto)

if gui_enabled() then
    local splash = TextWindow.new("Sensors Dissector")
    splash:set("Sensors Protocol Dissector loaded successfully!\n\n" ..
                "Protocol: Sensors\n" ..
                "Port: UDP 5000 + Auto-detection on all UDP ports\n\n" ..
                "Handshake (1 byte):\n" ..
                "  0x01 - SYN (Manager → Server)\n" ..
                "  0x02 - SYN-ACK (Server → Manager)\n" ..
                "  0x03 - ACK (Manager → Server)\n" ..
                "  0x04 - FIN (Server → Manager)\n\n" ..
                "Sensor Messages (9+ bytes):\n" ..
                "  - Registration (9 bytes)\n" ..
                "  - Response (9 bytes)\n" ..
                "  - Data/Low Battery (13+ bytes)\n\n" ..
                "Server Messages (5 bytes):\n" ..
                "  - ACK/Error/Ping responses\n\n" ..
                "Supported sensors:\n" ..
                "  - ThermoNode (4 params, 21 bytes)\n" ..
                "  - WindSense (4 params, 20 bytes)\n" ..
                "  - RainDetect (4 params, 19 bytes)\n" ..
                "  - AirQualityBox (3 params, 19 bytes)\n\n" ..
                "Works on UDP port!")
end