from pathlib import Path
import re,struct
r=Path('sources/linux-4.19.191-stock-reconstruction');b=Path('analysis/vendor-artifacts/bl8000/vendor-4.19.Image').read_bytes();s=(r/'drivers/regulator/mt6359p-regulator.c').read_text();h=(r/'include/linux/mfd/mt6359p/registers.h').read_text().replace('\\\n',' ');defs=dict(re.findall(r'^#define\s+(\w+)\s+([^\n]+)',h,re.M));defs['BIT']='';base=0xffffff8008080000

def val(s):
 s=s.strip().replace("(unsigned int)", "")
 if re.fullmatch(r'0[xX][0-9a-fA-F]+|\d+',s):return int(s,0)
 s=re.sub(r'BIT\((\d+)\)',lambda m:str(1<<int(m[1])),s)
 s=re.sub(r'\b[A-Za-z_]\w*\b',lambda m:str(val(defs[m[0]])) if m[0] in defs else m[0],s)
 assert re.fullmatch(r'[\d\s()<>|&+*xabcdefABCDEF-]+',s),s
 return eval(s,{'__builtins__':{}},{})

sourcetext=s
flat=s.replace('\\\n',' ');mac={}
for line in flat.splitlines():
 m=re.match(r'#define (MT_BUCK|MT_LDO_REGULAR|MT_LDO_NON_REGULAR|MT_REG_FIXED|MT_LDO_SPECIFIC)\(([^)]*)\)(.*)',line)
 if m:mac[m[1]]=([x.strip() for x in m[2].split(',')],m[3])
arr=s[s.index('static struct mt6359_regulator_info mt6359_regulators[]'):];arr=arr[:arr.index('\n};')]
count=0
refs={}
for m in re.finditer(r'\b(MT_\w+)\((.*?)\)(?:,|\s*\n)',arr,re.S):
 kind=m[1];args=[x.strip() for x in m[2].split(',')];params,body=mac[kind];assert len(params)==len(args),(kind,len(params),len(args));d=dict(zip(params,args));name=d['_name'];off=0x1d0fce8+count*0x258;ptr=struct.unpack_from('<Q',b,off+0x90)[0];actual=b[ptr-base:b.index(b'\0',ptr-base)].decode();assert name==actual,(name,actual)
 for field,ptr_off in [('_volt_table',0x108),('volt_ranges',0xf8)]:
  if field in d:refs[d[field]]=struct.unpack_from('<Q',b,off+ptr_off)[0]-base
 keys=['da_vsel_reg','da_vsel_mask','da_vsel_shift','da_reg','qi','modeset_reg','modeset_mask','modeset_shift','lp_mode_reg','lp_mode_mask','lp_mode_shift']
 fields=dict(re.findall(r'\.(\w+)\s*=\s*([^,\n}]+)',body));expected=[]
 for key in keys:
  expr=fields.get(key,'0')
  expr=re.sub(r'\b\w+\b',lambda t:d.get(t[0],t[0]),expr)
  expr=re.sub(r'BIT\((.*?)\)',lambda t:str(1<<val(t[1])),expr)
  expected.append(val(expr))
 actual=struct.unpack_from('<11I',b,off+0x228);assert tuple(expected)==actual,(name,expected,actual)
 count+=1
print('Verified',count,'factory regulator names and eleven register/mask/shift fields per entry')

n=0
for m in re.finditer(r'static const u32 (\w+_voltages)\[\] = \{(.*?)\};',sourcetext,re.S):
 if m[1] not in refs:continue
 values=[val(x) for x in m[2].split(',') if x.strip()];off=refs[m[1]];assert tuple(values)==struct.unpack_from('<%dI'%len(values),b,off),m[1];n+=1
for m in re.finditer(r'static const struct regulator_linear_range (mt_volt_range\d+)\[\] = \{(.*?)\};',sourcetext,re.S):
 if m[1] not in refs:continue
 values=[]
 for args in re.findall(r'REGULATOR_LINEAR_RANGE\((.*?)\)',m[2]):values.extend(val(x) for x in args.split(','))
 off=refs[m[1]];assert tuple(values)==struct.unpack_from('<%dI'%len(values),b,off),m[1];n+=1
print('Verified',n,'voltage/range arrays against factory Image')
