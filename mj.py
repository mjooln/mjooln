import mjooln as mj
from mjooln import *
from mjooln.primitives import Word, Strand, Strands

# Sample words
user = Word("user")
admin = Word("admin")
data = Word("data")
profile = Word("profile")
token = Word("token")

# Sample strands
user_profile = Strand("user_profile")
admin_data = Strand("admin_data")
user_profile_data = Strand("user_profile_data")

# Sample strands collection
strands1 = Strands("user_profile", "admin_data")

print(f"mjooln {mj.__version__} loaded")
print(f"  words:   user, admin, data, profile, token")
print(f"  strands: user_profile, admin_data, user_profile_data")
print(f"  strands: strands1")
