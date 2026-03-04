#!/bin/bash
# scripts/setup_gpio_permissions.sh
echo "Setting up GPIO permissions for RetroGamingProject..."

# Add user to gpio group if not already
if ! groups $USER | grep -q '\bgpio\b'; then
    echo "Adding $USER to gpio group..."
    sudo usermod -a -G gpio $USER
    echo "You may need to logout/login for changes to take effect"
else
    echo "$USER is already in gpio group"
fi

# Check udev rules
if [ ! -f /etc/udev/rules.d/99-gpio.rules ]; then
    echo "Creating udev rules for GPIO..."
    echo 'SUBSYSTEM=="gpio", KERNEL=="gpiochip*", GROUP="gpio", MODE="0660"' | sudo tee /etc/udev/rules.d/99-gpio.rules
    sudo udevadm control --reload-rules
    sudo udevadm trigger
    echo "Udev rules created. A reboot may be required."
else
    echo "GPIO udev rules already exist"
fi

# Install required packages
echo "Installing Python GPIO library..."
sudo apt-get update
sudo apt-get install -y python3-rpi.gpio

echo ""
echo "GPIO setup complete!"
echo "To test GPIO: python tests/test_gpio_integration.py"
echo "For simple test: python tests/test_buttons_simple.py"