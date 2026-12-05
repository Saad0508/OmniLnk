import socket
import psutil
import urllib3
import json


TEST_URL = "https://api.ipify.org?format=json"


def get_active_ipv4_interfaces():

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

                # Ignore loopback and APIPA addresses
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


def test_interface(interface):

    name = interface["name"]
    local_ip = interface["ip"]

    print("\n" + "=" * 60)
    print(f"Testing: {name}")
    print(f"Local IP: {local_ip}")
    print(f"Link Speed: {interface['speed']} Mbps")
    print("=" * 60)

    http = urllib3.PoolManager(
        source_address=(local_ip, 0),
        timeout=urllib3.Timeout(
            connect=10,
            read=10
        )
    )

    try:

        response = http.request(
            "GET",
            TEST_URL
        )

        if response.status != 200:
            print(f"❌ HTTP status: {response.status}")
            return

        data = json.loads(
            response.data.decode("utf-8")
        )

        public_ip = data.get("ip")

        print("Internet Access : ✓ YES")
        print("Public IP       :", public_ip)

    except Exception as error:

        print("Internet Access : ❌ NO")
        print("Error           :", error)


def main():

    print("\n")
    print("=" * 60)
    print("             OMNILNK CONNECTION MANAGER")
    print("=" * 60)

    interfaces = get_active_ipv4_interfaces()

    if not interfaces:

        print("❌ No active IPv4 interfaces found.")
        return

    print(
        f"\nFound {len(interfaces)} active interface(s).\n"
    )

    for interface in interfaces:
        test_interface(interface)

    print("\n" + "=" * 60)
    print("              CONNECTION TEST COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()