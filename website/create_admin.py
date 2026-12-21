import os,getpass,pymysql
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
load_dotenv()
email=input("Admin email: ").strip().lower()
name=input("Admin name: ").strip() or "GlowUp Admin"
pw=getpass.getpass("Admin password (min 8 chars): ")
if len(pw)<8: raise SystemExit("Password too short.")
c=pymysql.connect(host=os.getenv("DB_HOST","localhost"),user=os.getenv("DB_USER","root"),
 password=os.getenv("DB_PASSWORD",""),database=os.getenv("DB_NAME","glowup_portfolio_v2"),autocommit=True)
with c.cursor() as cur:
 cur.execute("""INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,'admin')
 ON DUPLICATE KEY UPDATE name=VALUES(name),password_hash=VALUES(password_hash),role='admin'""",
 (name,email,generate_password_hash(pw)))
c.close(); print("Admin account ready.")
