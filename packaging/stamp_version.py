"""Copy VERSION from src/foldy/constants.py into version_info.txt, so a release only bumps one number."""
import os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "src"))
from foldy.constants import VERSION
nums = (VERSION.split(".") + ["0"] * 4)[:4]
p = os.path.join(here, "version_info.txt")
s = open(p, encoding="utf-8").read()
s = re.sub(r"(filevers|prodvers)=\([\d, ]+\)", lambda m: f"{m[1]}=({', '.join(nums)})", s)
s = re.sub(r"('(?:File|Product)Version', ')[\d.]+'", lambda m: m[1] + ".".join(nums) + "'", s)
open(p, "w", encoding="utf-8").write(s)
print("version_info.txt ->", ".".join(nums))
