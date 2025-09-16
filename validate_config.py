#!/usr/bin/env python3

import sys
import os
import requests
import urllib3
from urllib.parse import urljoin

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def validate_config():
    """Validate UniFi configuration and connectivity"""

    # Check if config file exists
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'unifi_config.py')

    if not os.path.exists(config_path):
        print("❌ Configuration file not found!")
        print(f"Expected location: {config_path}")
        print("Please create unifi_config.py based on unifi_config_example.py")
        return False

    print("✅ Configuration file found")

    # Import configuration
    sys.path.insert(0, os.path.dirname(config_path))
    try:
        import unifi_config
        print("✅ Configuration file imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import configuration: {e}")
        return False

    # Check required settings
    required_settings = ['CONTROLLER_URL', 'USERNAME', 'PASSWORD', 'SITE']
    for setting in required_settings:
        if not hasattr(unifi_config, setting):
            print(f"❌ Missing required setting: {setting}")
            return False

        value = getattr(unifi_config, setting)
        if not value or value in ['your-controller-ip', 'your-username', 'your-password']:
            print(f"❌ Please update {setting} with your actual value")
            return False

    print("✅ All required configuration settings present")

    # Test controller connectivity
    print(f"🔗 Testing connection to {unifi_config.CONTROLLER_URL}...")

    session = requests.Session()
    session.verify = False

    try:
        # Test basic connectivity
        response = session.get(unifi_config.CONTROLLER_URL, timeout=10)
        print("✅ Controller is reachable")

        # Test login
        login_url = urljoin(unifi_config.CONTROLLER_URL, '/api/auth/login')
        login_data = {
            'username': unifi_config.USERNAME,
            'password': unifi_config.PASSWORD
        }

        response = session.post(login_url, json=login_data, timeout=30)

        if response.status_code == 200:
            print("✅ Authentication successful")

            # Test API access
            api_url = urljoin(unifi_config.CONTROLLER_URL, f'/proxy/network/api/s/{unifi_config.SITE}/rest/portconf')
            response = session.get(api_url, timeout=30)

            if response.status_code == 200:
                print("✅ API access working")

                # Check for WAN interfaces
                wan_count = 0
                for interface in response.json().get('data', []):
                    if interface.get('attr_hidden_id', '').startswith('WAN'):
                        wan_count += 1

                if wan_count > 0:
                    print(f"✅ Found {wan_count} WAN interface(s)")
                else:
                    print("⚠️  No WAN interfaces found - this may cause issues")

            else:
                print(f"❌ API access failed: HTTP {response.status_code}")
                return False

        else:
            print(f"❌ Authentication failed: HTTP {response.status_code}")
            print("Please check your username and password")
            return False

    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to controller")
        print("Please check the CONTROLLER_URL and network connectivity")
        return False
    except requests.exceptions.Timeout:
        print("❌ Connection timeout")
        print("Controller may be slow to respond or unreachable")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

    print("\n🎉 All validation checks passed!")
    print("Your configuration is ready for use with unifi_snat_automation.py")
    return True

if __name__ == '__main__':
    success = validate_config()
    sys.exit(0 if success else 1)