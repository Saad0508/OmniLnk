import psutil
import socket


def get_network_interfaces():

    interfaces = psutil.net_if_addrs()
    stats = psutil.net_if_stats()

    networks = []

    for name, addresses in interfaces.items():

        if name not in stats:
            continue

        interface = stats[name]

        ipv4 = None
        mac = None

        for address in addresses:

            if address.family == socket.AF_INET:
                ipv4 = address.address

            elif (
                hasattr(psutil, "AF_LINK")
                and address.family == psutil.AF_LINK
            ):
                mac = address.address

        # Ignore disconnected interfaces
        if not interface.isup:
            continue

        # Ignore loopback
        if ipv4 == "127.0.0.1":
            continue

        networks.append({
            "name": name,
            "speed": interface.speed,
            "mtu": interface.mtu,
            "ipv4": ipv4,
            "mac": mac
        })

    return networks


def show_networks():

    networks = get_network_interfaces()

    print("\n")
    print("=" * 70)
    print("                    OMNILNK")
    print("              NETWORK MANAGER")
    print("=" * 70)

    if not networks:
        print("\n❌ No usable network interfaces found.")
        return

    for index, network in enumerate(networks, start=1):

        print(f"\n[{index}] {network['name']}")
        print("-" * 40)
        print(f"IPv4       : {network['ipv4']}")
        print(f"MAC        : {network['mac']}")
        print(f"Link Speed : {network['speed']} Mbps")
        print(f"MTU        : {network['mtu']}")

    print("\n" + "=" * 70)
    print(f"Active connections detected: {len(networks)}")
    print("=" * 70)


if __name__ == "__main__":
    show_networks()