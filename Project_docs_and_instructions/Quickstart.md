UBUNTU:

sudo apt update
sudo apt install -y python3.12 python3.12-venv postgresql-16 redis-server
sudo systemctl start postgresql redis-server

cd backend

python3.12 -m venv venv
source venv/bin/activate  

pip install --upgrade pip
pip install -r requirements.txt


CAMERA CONFIG
sudo apt install nmap
sudo nmap -sn 'CAM_IP_ADDRESS'
sudo apt install ffmpeg 
ffplay rtsp://admin:password@192.168.1.100:554/stream