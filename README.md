# UniFi SNAT Bulk Automation

This tool automates the creation of SNAT (Source Network Address Translation) rules in UniFi Network Controllers. It's designed to handle bulk creation of rules for large IP ranges, making it perfect for environments with many containers or VMs that need specific outbound IP mappings.

## Features

- **Bulk SNAT Rule Creation**: Create hundreds of SNAT rules efficiently
- **Automatic Index Management**: Automatically detects existing rule indices and avoids conflicts
- **Dry Run Mode**: Preview changes before applying them
- **Rate Limiting**: Configurable delays between rule creations to avoid overwhelming the controller
- **Flexible IP Ranges**: Support for any IP range configuration
- **Error Handling**: Robust error handling and logging
- **WAN Interface Auto-Detection**: Automatically finds and uses appropriate WAN interfaces

## Prerequisites

- Python 3.6 or higher
- UniFi Network Controller (UniFi OS)
- Administrative access to the UniFi Controller
- Network environment with appropriate VLAN/routing configuration

## Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/yourusername/unifi_snat_bulk.git
   cd unifi_snat_bulk
   ```

2. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create your configuration file:
   ```bash
   cp unifi_config_example.py unifi_config.py
   ```

4. Edit `unifi_config.py` with your UniFi Controller settings:
   ```python
   CONTROLLER_URL = "https://your-controller-ip:443"
   USERNAME = "your-admin-username"
   PASSWORD = "your-admin-password"
   SITE = "default"  # Usually 'default' for most setups
   ```

## Usage

### Basic Usage

Create SNAT rules mapping internal IPs `192.168.18.130-253` to public IPs `1.2.3.130-253`:

```bash
python3 unifi_snat_automation.py \
  --internal-base 192.168.18 \
  --public-base 1.2.3 \
  --start-host 130 \
  --end-host 253
```

### Dry Run Mode

Preview what rules would be created without making changes:

```bash
python3 unifi_snat_automation.py \
  --internal-base 192.168.18 \
  --public-base 1.2.3 \
  --start-host 130 \
  --end-host 253 \
  --dry-run
```

### Custom Rule Index

Specify a custom starting rule index:

```bash
python3 unifi_snat_automation.py \
  --internal-base 192.168.18 \
  --public-base 1.2.3 \
  --start-host 130 \
  --end-host 253 \
  --index-base 3000
```

### Slower Rate Limiting

Add delays between rule creations (useful for busy controllers):

```bash
python3 unifi_snat_automation.py \
  --internal-base 192.168.18 \
  --public-base 1.2.3 \
  --start-host 130 \
  --end-host 253 \
  --rate-limit 1.0
```

## Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--internal-base` | Internal IP base (first 3 octets) | Required |
| `--public-base` | Public IP base (first 3 octets) | Required |
| `--start-host` | Starting host number (4th octet) | 130 |
| `--end-host` | Ending host number (4th octet) | 253 |
| `--index-base` | Base rule index (auto-detected if not specified) | Auto |
| `--dry-run` | Show what would be done without making changes | False |
| `--rate-limit` | Delay between rule creations (seconds) | 0.5 |

## Examples

### Docker Macvlan Network

For a Docker macvlan network with containers in the 192.168.18.x range:

```bash
# Create SNAT rules for containers 192.168.18.130-253 -> 1.2.3.130-253
python3 unifi_snat_automation.py \
  --internal-base 192.168.18 \
  --public-base 1.2.3 \
  --start-host 130 \
  --end-host 253
```

### Custom Range

For a smaller range (e.g., only 20 IPs):

```bash
# Create SNAT rules for 192.168.20.100-119 -> 1.2.3.100-119
python3 unifi_snat_automation.py \
  --internal-base 192.168.20 \
  --public-base 1.2.3 \
  --start-host 100 \
  --end-host 119
```

## How It Works

1. **Authentication**: Logs into the UniFi Controller using the provided credentials
2. **WAN Interface Discovery**: Automatically finds available WAN interfaces
3. **Index Detection**: Scans existing firewall rules to find the highest rule index
4. **Rule Creation**: Creates SNAT rules with incrementing indices, mapping each internal IP to its corresponding public IP
5. **Rate Limiting**: Applies configurable delays between rule creations to avoid overwhelming the controller

## Troubleshooting

### Connection Issues

If you encounter SSL/TLS errors:
- Ensure your `CONTROLLER_URL` uses `https://` and the correct port (usually 443)
- The script automatically disables SSL verification for self-signed certificates

### Authentication Issues

- Verify your username and password in `unifi_config.py`
- Ensure the user has administrative privileges on the UniFi Controller
- Check that the controller is accessible from your network

### Rule Creation Failures

- Use `--dry-run` first to verify the configuration
- Check that your IP ranges don't conflict with existing network configurations
- Ensure you have sufficient public IPs available for the specified range
- Verify that the WAN interface is properly configured

### Performance Issues

- Increase `--rate-limit` to add more delay between rule creations
- Create smaller batches by using smaller host ranges
- Monitor controller CPU usage during bulk operations

## Configuration Validation

Use the included validation script to check your configuration:

```bash
python3 validate_config.py
```

This will verify:
- Configuration file exists and is readable
- Controller connectivity
- Authentication credentials
- WAN interface availability

## Security Considerations

- **Never commit `unifi_config.py`** to version control (it's already in `.gitignore`)
- Use strong passwords for UniFi Controller access
- Consider using a dedicated service account for automation
- Regularly rotate credentials
- Monitor firewall rule changes through UniFi logs

## Network Architecture

This tool is designed for environments where:
- Internal devices/containers need specific outbound public IP addresses
- SNAT rules are preferred over traditional NAT/masquerading
- Large numbers of rules need to be created efficiently
- UniFi Network Controllers manage the routing infrastructure

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly with `--dry-run` mode
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This tool directly modifies firewall rules on your UniFi Controller. Always:
- Test in a non-production environment first
- Use `--dry-run` mode to preview changes
- Have a backup of your controller configuration
- Understand the network implications of SNAT rules

The authors are not responsible for any network disruptions or misconfigurations that may result from using this tool.