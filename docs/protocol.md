# StarV protocol notes

Source: Android v1.6.2, glasses/UsbImuProbe.kt and glasses/ImuTracker.kt, commit cc45ee24d67d0ab1526720f34df85a9fa30e62da. Android hardware observations: vendor HID IF3 interrupt IN 0x83 / OUT 0x03, IF4 IN 0x85 / OUT 0x05, 64 bytes, vendor usage page FF00, no numbered report ID. IF5 is not used for streaming. Windows HID collections are not raw Android endpoints; check their identity and HIDP_CAPS report lengths first. Windows APIs may require a zero report-ID byte before the 64-byte payload.

Sample packet: 42 at byte 0, big-endian checksum bytes 1–2 equal byte 0 plus bytes 3–39; 27 03 02 at bytes 3–5, sequence at 6, six little-endian float32 at offsets 8,12,16,20,24,28, unsigned little-endian microseconds at 32 and seconds at 36, FF at 40. Provisional accel m/s² and gyro rad/s. Android reported about 502 Hz during enabled streaming. Fusion warmup 1 second then 250 stationary samples; gravity corrects tilt but not yaw.

Command payload references (offline only):
- Frequency query: 42 00 0F 06 03 06 00 FF, zero padded.
- IMU enable: 42 00 46 3E 03 01 01 00 03, zeros through byte 62, FF at 63.
- IMU disable: 42 00 45 3E 03 01 00 00 03, same padding.
- HID stream enable: 42 00 11 06 03 07 01 FF, zero padded.
- HID stream disable: 42 00 10 06 03 07 00 FF, zero padded.
- ACK observed on control collection: 42 ... ... 08 29 01 03 <command> 00 FF (command 01 or 07, status zero). Validate transfer and ACK separately.

No active commands are sent by this starter. Do not assume streaming frequency setting, axis mapping, collection paths or write length on Windows. Avoid competing vendor software. Test bounded sessions with acknowledged cleanup before increasing duration.

References: [Microsoft HID reports](https://learn.microsoft.com/windows-hardware/drivers/hid/obtaining-hid-reports), [sending HID reports](https://learn.microsoft.com/windows-hardware/drivers/hid/sending-hid-reports), [HID API](https://learn.microsoft.com/windows-hardware/drivers/hid/hid-api).
