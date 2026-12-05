import psutil
import socket
import urllib3
import time


TEST_URL = "https://speed.cloudflare.com/__down?bytes=50000000"


def get_interfaces():

    interfaces = psutil.net_if_addrs()
    stats = psutil.net_if_stats()

    results = []

    for name, addresses in interfaces.items():

        if name not in stats:
            continue

        if not stats[name].isup:
            continue

        for address in addresses:

            if address.family == socket.AF_INET:

                ip = address.address

                if ip.startswith("127."):
                    continue

                if ip.startswith("169.254."):
                    continue

                results.append({
                    "name": name,
                    "ip": ip,
                    "speed": stats[name].speed
                })

    return results


def speed_test(interface):

    name = interface["name"]
    local_ip = interface["ip"]

    print("\n" + "=" * 60)
    print(f"TESTING: {name}")
    print("=" * 60)

    print(f"Local IP  : {local_ip}")
    print(f"Link Speed: {interface['speed']} Mbps")
    print("Testing internet download speed...")

    try:

        http = urllib3.PoolManager(
            source_address=(local_ip, 0),
            timeout=urllib3.Timeout(
                connect=10,
                read=30
            )
        )

        start_time = time.perf_counter()

        response = http.request(
            "GET",
            TEST_URL,
            preload_content=False
        )

        total_bytes = 0

        while True:

            data = response.read(1024 * 1024)

            if not data:
                break

            total_bytes += len(data)

        response.release_conn()

        elapsed = time.perf_counter() - start_time

        speed_mbps = (
            total_bytes * 8
            / elapsed
            / 1_000_000
        )

        print(f"Downloaded : {total_bytes / 1024 / 1024:.2f} MB")
        print(f"Time       : {elapsed:.2f} seconds")
        print(f"Speed      : {speed_mbps:.2f} Mbps")

        return speed_mbps

    except Exception as error:

        print("❌ Speed test failed")
        print("Error:", error)

        return None


def main():

    print("\n")
    print("=" * 60)
    print("             OMNILNK SPEED TEST")
    print("=" * 60)

    interfaces = get_interfaces()

    results = []

    for interface in interfaces:

        speed = speed_test(interface)

        if speed is not None:

            results.append({
                "name": interface["name"],
                "speed": speed
            })

    print("\n")
    print("=" * 60)
    print("              OMNILNK SPEED RESULTS")
    print("=" * 60)

    for result in results:

        print(
            f"{result['name']:<20}"
            f"{result['speed']:>10.2f} Mbps"
        )

    print("=" * 60)


if __name__ == "__main__":
    main()