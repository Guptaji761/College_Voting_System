from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Initialize Limiter with the client's IP address as the key
limiter = Limiter(key_func=get_remote_address)