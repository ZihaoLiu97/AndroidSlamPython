import struct
import zlib

MAGIC = 0xAABBCCDD
topics = {}
def crc32_compatible(data: bytes) -> int:
    return (~zlib.crc32(data) & 0xFFFFFFFF)

def read_file_header(f):
    magic = struct.unpack('<I', f.read(4))[0]
    if magic != MAGIC:
        raise ValueError(f"Invalid file header magic: {magic:#x}")

    topic_count = struct.unpack('<H', f.read(2))[0]

    for _ in range(topic_count):
        topic_id = struct.unpack('<H', f.read(2))[0]
        name_len = struct.unpack('<H', f.read(2))[0]
        name = f.read(name_len).decode('utf-8')
        topics[topic_id] = name
    print("Topics:", topics)
    return topics


def read_next_batch(f):
    raw = f.read(4)
    if not raw:
        return None

    magic = struct.unpack('<I', raw)[0]
    if magic != MAGIC:
        raise ValueError(f"Invalid batch magic: {magic:#x}")

    body_length_bytes = f.read(4)
    if len(body_length_bytes) != 4:
        raise EOFError("Incomplete body_length")
    body_length = struct.unpack('<I', body_length_bytes)[0]

    body = f.read(body_length)
    if len(body) != body_length:
        raise EOFError("Incomplete body")

    crc_bytes = f.read(4)
    if len(crc_bytes) != 4:
        raise EOFError("Incomplete crc")
    crc_file = struct.unpack('<I', crc_bytes)[0]

    crc_calc = (zlib.crc32(body) & 0xFFFFFFFF)
    if crc_file != crc_calc:
        print(f"CRC mismatch: file={crc_file:#x}, calc={crc_calc:#x}")

    # 解析消息
    offset = 0
    messages = []
    while offset < len(body):
        if offset + 14 > len(body):
            raise EOFError("Incomplete message header")
        timestamp = struct.unpack_from('<Q', body, offset)[0]; offset += 8
        topic_id = struct.unpack_from('<H', body, offset)[0]; offset += 2
        payload_len = struct.unpack_from('<I', body, offset)[0]; offset += 4
        if offset + payload_len > len(body):
            raise EOFError("Incomplete payload")
        payload = body[offset:offset+payload_len]
        offset += payload_len

        messages.append({
            "timestamp": timestamp,
            "topic": topics[topic_id],
            "payload_len": payload_len,
            "payload_preview": payload[:16]  # 只打印前16字节
        })
        print(f"Timestamp: {timestamp}, Topic: {topics[topic_id]}, Length: {payload_len}")

    return {"messages": messages, "crc_file": crc_file, "crc_calc": crc_calc}
def read_bag_file(filename):
    with open(filename, 'rb') as f:
        import io
        f = io.BufferedReader(f)
        topics = read_file_header(f)
        batch_idx = 0
        while True:
            try:
                messages = read_next_batch(f)
                if messages is None:
                    break
                print(f"Batch {batch_idx}, messages: {len(messages)}")
                batch_idx += 1
            except EOFError:
                break
            except Exception as e:
                print("Error reading batch:", e)
                break

if __name__ == "__main__":
    filename = "record_0.bag"
    read_bag_file(filename)
