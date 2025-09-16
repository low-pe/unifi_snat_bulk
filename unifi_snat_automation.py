#!/usr/bin/env python3

import requests
import argparse
import sys
import os
import time
from urllib.parse import urljoin
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def import_config():
    """Import configuration from unifi_config.py"""
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'unifi_config.py')

    if not os.path.exists(config_path):
        print(f"Error: Configuration file not found at {config_path}")
        print("Please create unifi_config.py based on unifi_config_example.py")
        sys.exit(1)

    # Import the config module
    sys.path.insert(0, os.path.dirname(config_path))
    try:
        import unifi_config
        return unifi_config
    except ImportError as e:
        print(f"Error importing configuration: {e}")
        sys.exit(1)

class UniFiController:
    def __init__(self, url, username, password, site='default'):
        self.url = url.rstrip('/')
        self.username = username
        self.password = password
        self.site = site
        self.session = requests.Session()
        self.session.verify = False
        self.csrf_token = None

    def login(self):
        """Login to UniFi controller"""
        login_url = urljoin(self.url, '/api/auth/login')

        login_data = {
            'username': self.username,
            'password': self.password
        }

        try:
            response = self.session.post(login_url, json=login_data, timeout=30)
            response.raise_for_status()

            # Extract CSRF token from response headers
            self.csrf_token = response.headers.get('x-csrf-token')
            if self.csrf_token:
                self.session.headers.update({'x-csrf-token': self.csrf_token})

            print("Successfully logged in to UniFi controller")
            return True

        except requests.exceptions.RequestException as e:
            print(f"Login failed: {e}")
            return False

    def get_wan_interfaces(self):
        """Get WAN interface information"""
        try:
            url = urljoin(self.url, f'/proxy/network/api/s/{self.site}/rest/portconf')
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            wan_interfaces = []
            for interface in response.json().get('data', []):
                if interface.get('attr_hidden_id', '').startswith('WAN'):
                    wan_interfaces.append({
                        'id': interface.get('_id'),
                        'name': interface.get('name'),
                        'attr_hidden_id': interface.get('attr_hidden_id')
                    })

            return wan_interfaces

        except requests.exceptions.RequestException as e:
            print(f"Failed to get WAN interfaces: {e}")
            return []

    def get_existing_snat_rules(self):
        """Get existing SNAT rules to find the highest index"""
        try:
            url = urljoin(self.url, f'/proxy/network/api/s/{self.site}/rest/firewallrule')
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            max_index = 2000  # Default starting point
            snat_rules = []

            for rule in response.json().get('data', []):
                if rule.get('ruleset') == 'WAN_OUT' and rule.get('rule_index'):
                    rule_index = int(rule.get('rule_index'))
                    max_index = max(max_index, rule_index)

                    # Check if it's a SNAT rule
                    if rule.get('action') == 'ACCEPT' and rule.get('nat_outbound_ip'):
                        snat_rules.append({
                            'index': rule_index,
                            'src_address': rule.get('src_address'),
                            'nat_outbound_ip': rule.get('nat_outbound_ip'),
                            'name': rule.get('name', 'Unnamed')
                        })

            print(f"Found {len(snat_rules)} existing SNAT rules")
            print(f"Highest rule index found: {max_index}")

            return snat_rules, max_index

        except requests.exceptions.RequestException as e:
            print(f"Failed to get existing SNAT rules: {e}")
            return [], 2000

    def create_snat_rule(self, internal_ip, public_ip, wan_interface_id, rule_index, dry_run=False):
        """Create a SNAT rule"""
        rule_data = {
            'name': f'SNAT {internal_ip} -> {public_ip}',
            'ruleset': 'WAN_OUT',
            'rule_index': str(rule_index),
            'action': 'ACCEPT',
            'protocol_match_excepted': False,
            'logging': False,
            'state_established': True,
            'state_invalid': False,
            'state_new': True,
            'state_related': True,
            'src_address': internal_ip,
            'src_mac_address': '',
            'src_networkconf_id': '',
            'src_networkconf_type': '',
            'dst_address': '',
            'dst_mac_address': '',
            'dst_networkconf_id': '',
            'dst_networkconf_type': '',
            'src_port': '',
            'dst_port': '',
            'icmp_typename': '',
            'proto': 'all',
            'ip_sec': '',
            'action_allow': True,
            'action_drop': False,
            'action_reject': False,
            'nat_outbound_ip': public_ip,
            'nat_outbound_port': '',
            'ipsec': '',
            'gateway_name': '',
            'gateway_uuid': '',
            'wan_networkconf_id': wan_interface_id,
            'wan_networkconf_type': 'wan',
            'openvpn_remote_user_id': '',
            'radius_profile_id': ''
        }

        if dry_run:
            print(f"[DRY RUN] Would create SNAT rule: {internal_ip} -> {public_ip} (index: {rule_index})")
            return True

        try:
            url = urljoin(self.url, f'/proxy/network/api/s/{self.site}/rest/firewallrule')
            response = self.session.post(url, json=rule_data, timeout=30)
            response.raise_for_status()

            print(f"Created SNAT rule: {internal_ip} -> {public_ip} (index: {rule_index})")
            return True

        except requests.exceptions.RequestException as e:
            print(f"Failed to create SNAT rule for {internal_ip}: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response content: {e.response.text}")
            return False

    def logout(self):
        """Logout from UniFi controller"""
        try:
            logout_url = urljoin(self.url, '/api/auth/logout')
            self.session.post(logout_url, timeout=10)
            print("Logged out from UniFi controller")
        except:
            pass

def generate_ip_range(base_ip, start_host, end_host):
    """Generate IP addresses in the specified range"""
    base_parts = base_ip.split('.')
    if len(base_parts) != 3:
        raise ValueError("Base IP should be in format 'x.x.x' (first 3 octets)")

    for host in range(start_host, end_host + 1):
        yield f"{base_ip}.{host}"

def main():
    parser = argparse.ArgumentParser(description='UniFi SNAT Rule Automation')
    parser.add_argument('--internal-base', required=True,
                       help='Internal IP base (e.g., 192.168.18)')
    parser.add_argument('--public-base', required=True,
                       help='Public IP base (e.g., 1.2.3)')
    parser.add_argument('--start-host', type=int, default=130,
                       help='Starting host number (default: 130)')
    parser.add_argument('--end-host', type=int, default=253,
                       help='Ending host number (default: 253)')
    parser.add_argument('--index-base', type=int, default=None,
                       help='Base rule index (auto-detected if not specified)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Show what would be done without making changes')
    parser.add_argument('--rate-limit', type=float, default=0.5,
                       help='Delay between rule creations in seconds (default: 0.5)')

    args = parser.parse_args()

    # Import configuration
    config = import_config()

    # Initialize controller
    controller = UniFiController(
        config.CONTROLLER_URL,
        config.USERNAME,
        config.PASSWORD,
        config.SITE
    )

    # Login
    if not controller.login():
        sys.exit(1)

    try:
        # Get WAN interfaces
        wan_interfaces = controller.get_wan_interfaces()
        if not wan_interfaces:
            print("No WAN interfaces found!")
            sys.exit(1)

        # Use the first WAN interface
        wan_interface = wan_interfaces[0]
        print(f"Using WAN interface: {wan_interface['name']} ({wan_interface['attr_hidden_id']})")

        # Get existing SNAT rules and determine starting index
        existing_rules, max_existing_index = controller.get_existing_snat_rules()

        if args.index_base is not None:
            index_base = args.index_base
            print(f"Using specified index base: {index_base}")
        else:
            index_base = max_existing_index + 1
            print(f"Auto-detected index base: {index_base}")

        # Generate IP pairs and create rules
        internal_ips = list(generate_ip_range(args.internal_base, args.start_host, args.end_host))
        public_ips = list(generate_ip_range(args.public_base, args.start_host, args.end_host))

        if len(internal_ips) != len(public_ips):
            print("Error: Internal and public IP ranges have different sizes!")
            sys.exit(1)

        total_rules = len(internal_ips)
        print(f"Planning to create {total_rules} SNAT rules")

        if args.dry_run:
            print("\n=== DRY RUN MODE ===")

        success_count = 0

        for i, (internal_ip, public_ip) in enumerate(zip(internal_ips, public_ips)):
            rule_index = index_base + i

            if controller.create_snat_rule(
                internal_ip,
                public_ip,
                wan_interface['id'],
                rule_index,
                args.dry_run
            ):
                success_count += 1

            # Rate limiting
            if args.rate_limit > 0 and i < total_rules - 1:
                time.sleep(args.rate_limit)

        if args.dry_run:
            print(f"\n[DRY RUN] Would have created {success_count}/{total_rules} SNAT rules")
        else:
            print(f"\nSuccessfully created {success_count}/{total_rules} SNAT rules")

    finally:
        controller.logout()

if __name__ == '__main__':
    main()