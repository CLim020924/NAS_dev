"""Verify (default) or extract a NAS recovery archive using this Windows profile."""
from pathlib import Path,PurePosixPath
import ctypes,ctypes.wintypes as W,subprocess,json,hashlib,tarfile,time,sys,os,shutil,tempfile
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
class BLOB(ctypes.Structure):_fields_=[('cbData',W.DWORD),('pbData',ctypes.POINTER(ctypes.c_ubyte))]
def unseal(data):
 buf=ctypes.create_string_buffer(data);inp=BLOB(len(data),ctypes.cast(buf,ctypes.POINTER(ctypes.c_ubyte)));out=BLOB()
 if not ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(inp),None,None,None,None,0,ctypes.byref(out)):raise ctypes.WinError()
 try:return ctypes.string_at(out.pbData,out.cbData)
 finally:ctypes.windll.kernel32.LocalFree(out.pbData)
def decrypt_process(archive,folder):
 age=str(folder/'age.exe') if (folder/'age.exe').exists() else shutil.which('age')
 assert age,'age executable not found'
 log=(folder/'verify-private.log').open('wb')
 proc=subprocess.Popen([age,'--decrypt','--identity','-',str(archive)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)
 proc.stdin.write(unseal((folder/'recovery-key.dpapi').read_bytes()));proc.stdin.close()
 return proc,log
def verify(folder):
 folder=Path(folder);archive=folder/'nas-full-backup.tar.age'
 expected_archive=json.loads((folder/'archive-transfer.json').read_text())
 def hash_stored_archive():
  h=hashlib.sha256();size=0
  with archive.open('rb') as f:
   while True:
    chunk=f.read(8*1024*1024)
    if not chunk:break
    h.update(chunk);size+=len(chunk)
  return h.hexdigest(),size
 pool=ThreadPoolExecutor(max_workers=1);cipher_hash=pool.submit(hash_stored_archive)
 proc,log=decrypt_process(archive,folder);manifest=None;seen=set();computed={};total=0;files=0;last=time.monotonic();start=last
 try:
  with tarfile.open(fileobj=proc.stdout,mode='r|') as tf:
   for member in tf:
    name=member.name
    while name.startswith('./'):name=name[2:]
    if name in ('','.'):continue
    if name=='__backup_manifest__.json':
     assert manifest is None;raw=tf.extractfile(member).read();manifest=json.loads(raw);continue
    assert manifest is not None,'Manifest must precede archive data'
    assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
    expected=manifest['entries'][name];assert name not in seen;seen.add(name)
    assert (member.uid,member.gid,member.mode)==(expected['uid'],expected['gid'],expected['mode']),'Owner/mode mismatch'
    if expected['type']=='file':
     if member.islnk():
      target=member.linkname
      while target.startswith('./'):target=target[2:]
      digest,size=computed[target]
     else:
      assert member.isfile();h=hashlib.sha256();size=0
      with tf.extractfile(member) as f:
       while True:
        chunk=f.read(8*1024*1024)
        if not chunk:break
        h.update(chunk);size+=len(chunk)
      digest=h.hexdigest()
     assert size==expected['size'] and digest==expected['sha256'],'File hash/size mismatch'
     computed[name]=(digest,size);total+=size;files+=1
    elif expected['type']=='directory':assert member.isdir()
    elif expected['type']=='symlink':assert member.issym() and member.linkname==expected['link']
    if time.monotonic()-last>30:print(json.dumps({'phase':'verify','files':files,'GiB':round(total/2**30,2),'elapsed_min':round((time.monotonic()-start)/60,1)}),flush=True);last=time.monotonic()
  # Drain any trailing data so age verifies authentication of the entire stream.
  while proc.stdout.read(1024*1024):pass
  assert proc.wait()==0,'age authentication/decryption failed; inspect private log'
  assert seen==set(manifest['entries']) and files==manifest['regular_files'] and total==manifest['regular_bytes']
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
  log.close()
  pool.shutdown(wait=True)
 stored_hash,stored_bytes=cipher_hash.result()
 assert stored_hash==expected_archive['sha256'] and stored_bytes==expected_archive['bytes'],'Stored archive SHA-256 differs from source'
 result={'archive_verification':'PASS','stored_archive_sha256':stored_hash,'stored_archive_bytes':stored_bytes,'all_file_hashes':'PASS','ownership_modes_and_links':'PASS','verified_files':files,'verified_bytes':total,'verified_entries':len(seen),'elapsed_seconds':round(time.monotonic()-start,1),'database':manifest['summary'],'key_protection':'Windows CurrentUser DPAPI; same profile required'}
 (folder/'VERIFICATION.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result),flush=True)
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='smoke':
  folder=Path(sys.argv[2]);p,log=decrypt_process(folder/'smoke.age',folder);data=p.stdout.read();assert p.wait()==0 and data==b'NAS-RECOVERY-SMOKE';log.close();print('RSA/age/DPAPI encryption round-trip PASS')
 elif len(sys.argv)>1 and sys.argv[1]=='decrypt-tar':
  destination=Path(sys.argv[2]);folder=Path(sys.argv[3]) if len(sys.argv)>3 else HERE
  assert not destination.exists(),'Refusing to overwrite destination'
  p,log=decrypt_process(folder/'nas-full-backup.tar.age',folder)
  with destination.open('xb') as f:
   while True:
    chunk=p.stdout.read(8*1024*1024)
    if not chunk:break
    f.write(chunk)
   assert p.wait()==0,'Decryption failed'
  log.close();print('Decrypted tar created; contains private data. Extract only on an isolated Linux restore host.')
 elif len(sys.argv)>1 and sys.argv[1]=='export-portable-key':
  from getpass import getpass
  from cryptography.hazmat.primitives import serialization
  folder=Path(sys.argv[2]) if len(sys.argv)>2 else HERE
  path=folder/'recovery-key-portable.encrypted.pem';assert not path.exists()
  password=getpass('Choose a strong recovery-key passphrase (12+ characters): ')
  assert len(password)>=12 and password==getpass('Repeat passphrase: ')
  key=serialization.load_pem_private_key(unseal((folder/'recovery-key.dpapi').read_bytes()),password=None)
  protected=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(password.encode()))
  path.write_bytes(protected);print('Portable encrypted key exported. Store its passphrase separately; do not put either in Git.')
 elif len(sys.argv)>1 and sys.argv[1] in ['--help','-h']:
  print('verify: python RECOVER.py [backup_folder]\ndecrypt tar: python RECOVER.py decrypt-tar NEW_OUTPUT.tar [backup_folder]\nportable key: python RECOVER.py export-portable-key [backup_folder] (interactive; requires cryptography)')
 else:verify(sys.argv[1] if len(sys.argv)>1 else HERE)
