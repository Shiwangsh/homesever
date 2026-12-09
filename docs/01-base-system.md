# 1. Base system

**Goal:** Kubuntu with a working Nvidia driver, Docker, and Docker allowed to use the GPU. Check each step before moving on.

## Install and update Kubuntu

```bash
sudo apt update && sudo apt full-upgrade -y
```

## Nvidia driver

```bash
sudo ubuntu-drivers install
sudo reboot
nvidia-smi        # must print a table with the GPU name
```

> If `nvidia-smi` fails after a kernel update, the driver did not rebuild for the new kernel. Run `sudo ubuntu-drivers install` again and reboot.

## Docker

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker      # or log out and back in
sudo systemctl enable docker
docker run --rm hello-world
```

## Nvidia Container Toolkit (GPU inside containers)

```bash
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey \
  | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
  | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
  | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
sudo apt update && sudo apt install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
docker run --rm --gpus all ubuntu nvidia-smi   # GPU table from inside a container
```

A "permission denied" on the Docker socket here means the group change hasn't applied yet: run `newgrp docker`.

## Laptop-as-server settings

System Settings → Power Management:
- **When laptop lid closed** → Do nothing
- No automatic sleep on AC power

Otherwise everything stops when the lid closes.

## Clone the repo

```bash
sudo apt install -y git make
git clone https://github.com/Shiwangsh/homeserver.git ~/homeserver
cd ~/homeserver
make setup     # checks everything on this page; rerun any time
```

✅ **Check:** `make setup` shows ✓ for Docker, Compose, the Nvidia driver, the toolkit and the nvidia runtime. Media drive failures are expected until page 2.
