#!/bin/bash
set -e

# 1. Install system dependencies
echo "Installing system dependencies..."
sudo apt-get update
sudo apt-get install -y python3-dev python3-pip python3-pillow libgraphicsmagick++-dev libwebp-dev git

# 2. Create and activate a virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi
echo "Activating virtual environment..."
source .venv/bin/activate

# 3. Force-reclone the rpi-rgb-led-matrix repository
echo "Removing old rpi-rgb-led-matrix directory to ensure a clean build..."
sudo rm -rf rpi-rgb-led-matrix
echo "Cloning a fresh copy of the rpi-rgb-led-matrix repository..."
git clone https://github.com/hzeller/rpi-rgb-led-matrix.git

# 4. Build and install the library
cd rpi-rgb-led-matrix
echo "Compiling the rpi-rgb-led-matrix library..."
make -j$(nproc) HARDWARE_DESC=adafruit-hat-pwm

cd bindings/python
echo "Fixing symbolic link required for the build..."
rm -rf rgbmatrix
ln -s . rgbmatrix
echo "Installing Python bindings into the virtual environment using 'make install'..."
# This library has a non-standard build process, so we use its provided Makefile target.
make install

cd ../../..

# 5. Grant permissions for real-time priority to remove runtime warnings
echo "Granting permission to set real-time thread priority..."
PYTHON_EXEC=$(readlink -f .venv/bin/python)
echo "Setting capabilities on $PYTHON_EXEC"
sudo setcap 'cap_sys_nice=eip' $PYTHON_EXEC

# 6. Add user to the gpio group to allow hardware access without sudo
echo "Adding current user to the gpio group..."
sudo usermod -a -G gpio $(whoami)

echo ""
echo "Installation complete!"
echo "The virtual environment is active."
echo "You can now run the test script with: python ledclock/main.py"
echo "If you open a new terminal, reactivate the venv with: source .venv/bin/activate"
