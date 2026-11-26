#!/bin/bash
echo "Fetching Cloudflare IPs..."
for ip in $(curl -s https://www.cloudflare.com/ips-v4); do
  sudo ufw allow from $ip to any port 80
  sudo ufw allow from $ip to any port 443
done
echo "Cloudflare rules applied."
