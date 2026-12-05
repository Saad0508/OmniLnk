import subprocess
import psutil
import socket


def get_interfaces():
    interfaces = psutil.net_if_addrs()
    stats = psutil.net_if_stats()

    results = []

    for name, addresses in interfaces.items():

        if name not in stats or not stats[name].isup:
            continue

        for address in addresses:

            if address.family == socket.AF_INET:

                ip = address.address

                if ip.startswith("127.") or ip.startswith("169.254."):
                    continue

                results.append({
                    "name": name,
                    "ip": ip,
                    "speed": stats[name].speed
                })

    return results


def show_windows_routes():

    print("\n" + "=" * 70)
    print("                    WINDOWS IPv4 ROUTING TABLE")
    print("=" * 70)

    result = subprocess.run(
        ["route", "print", "-4"],
        capture_output=True,
        text=True
    )

    print(result.stdout)


def test_source_binding(interface):

    name = interface["name"]
    local_ip = interface["ip"]

    print("\n" + "=" * 70)
    print(f"TESTING INTERFACE: {name}")
    print("=" * 70)

    print(f"Local IP : {local_ip}")
    print(f"Speed    : {interface['speed']} Mbps")

    try:

        sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        sock.settimeout(10)

        # Force the socket to use this local interface IP
        sock.bind((local_ip, 0))

        print("Socket successfully bound to:", local_ip)

        sock.connect(("1.1.1.1", 443))

        actual_local_ip, local_port = sock.getsockname()

        remote_ip, remote_port = sock.getpeername()

        print("Actual local IP :", actual_local_ip)
        print("Local port     :", local_port)
        print("Remote IP      :", remote_ip)
        print("Remote port    :", remote_port)

        print("✓ Connection established")

        sock.close()

    except Exception as error:

        print("❌ Connection failed:")
        print(error)


def main():

    print("\n")
    print("=" * 70)
    print("                 OMNILNK ROUTING TEST")
    print("=" * 70)

    interfaces = get_interfaces()

    print(
        f"\nActive interfaces found: {len(interfaces)}"
    )

    for interface in interfaces:

        print(
            f"\n{interface['name']}"
            f" → {interface['ip']}"
            f" → {interface['speed']} Mbps"
        )

    # Show Windows routing table
    show_windows_routes()

    # Test every active interface
    for interface in interfaces:
        test_source_binding(interface)

    print("\n" + "=" * 70)
    print("                  TEST COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()