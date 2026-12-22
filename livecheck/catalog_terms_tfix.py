import re
def case(m,new): return new[0].upper()+new[1:] if m.group(0)[0].isupper() else new
def sub(pat,new,s,fl=0): return re.sub(pat,lambda m:case(m,new),s,flags=fl)
def pt(s):
    for a,b in [(r'\bfreios\b','travões'),(r'\bfreio\b','travão'),(r'\bgarfos\b','forquilhas'),(r'\bSobrenome\b','Apelido'),(r'\bpneus? maci[çc]a\b',None),(r'\bCómoda:','Confortável:')]:
        if b: s=sub(a,b,s)
    s=re.sub(r'\b([Dd])o garfo\b',lambda m:m.group(1)+'a forquilha',s);s=re.sub(r'\bao garfo\b','à forquilha',s);s=re.sub(r'\bno garfo\b','na forquilha',s);s=re.sub(r'\bpelo garfo\b','pela forquilha',s);s=re.sub(r'\bO garfo\b','A forquilha',s);s=re.sub(r'\bo garfo\b','a forquilha',s)
    s=sub(r'\bgarfo\b','forquilha',s)
    s=re.sub(r'\b([Pp]neus?) maci[çc]a\b',lambda m:m.group(1)+' maciço',s)
    s=re.sub(r'\bCaptador(es)? de resina\b',lambda m:'Pastilha'+('s' if m.group(1) else '')+' de resina',s);s=re.sub(r'\bcaptador(es)? de resina\b',lambda m:'pastilha'+('s' if m.group(1) else '')+' de resina',s)
    return s
def it(s,title=''):
    s=re.sub(r'\b(G|g)iubbotto (rinfrescante|refrigerante)',lambda m:m.group(1).replace('G','G')+'ilet refrigerante' if m.group(1)=='G' else 'gilet refrigerante',s)
    s=re.sub(r'\bgiubbotto (rinfrescante|refrigerante)','gilet refrigerante',s)
    s=re.sub(r'\bgilet rinfrescante','gilet refrigerante',s);s=re.sub(r'\bGilet rinfrescante','Gilet refrigerante',s)
    return s
def de(s):
    s=re.sub(r'K(?:uehl|uhl)weste','Kühlweste',s);s=re.sub(r'\bFront Light\b','Frontlicht',s)
    return s
def fr(s):
    s=re.sub(r'sintérisée','frittée',s);s=re.sub(r'Sintérisée','Frittée',s);s=re.sub(r'sintérisé','fritté',s)
    s=re.sub(r'\bConector\b','Connecteur',s)
    return s
def uk(s):
    return re.sub(r'([Сс])вітловідбиваюч',lambda m:m.group(1)+'вітловідбивн',s)
def pl(s):
    return re.sub(r'(?<=[\w\)]) y (?=[A-Z0-9])',' i ',s)
def hu(s):
    return re.sub(r'\bKg\b','kg',s)
F={'pt':pt,'it':it,'de':de,'fr':fr,'uk':uk,'pl':pl,'hu':hu}
if __name__=='__main__':
    t='Verifica o modelo do seu patinete. Verifique. Do garfo e o garfo; freio e freios; Pneu maciça; captador de resina; Cómoda: x. Sobrenome'
    print(pt(t)); print(it('Giubbotto rinfrescante e gilet rinfrescante')); print(de('Kuehlweste Front Light')); print(fr('sintérisée Conector DC'))
