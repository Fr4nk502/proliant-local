#!/bin/bash
sudo ufw allow in on tailscale0 to any port 22
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 172.16.8.0/21 to any port 5000
echo 'y' | sudo ufw enable
sudo ufw status verbose
