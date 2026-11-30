from PIL import Image

SRC = ('/opt/data/cache/documents/native-inputs/'
       '001bfcf351af58b905fdbaf363d03b5546cef7865ce73afb8af81fdc048ea57d/'
       'img_c1225c879f6c.jpg')
OUT = '/opt/data/.tmp_ppt/unicom_logo.png'

im = Image.open(SRC).convert('RGB')
c = im.crop((1746 - 4, 45 - 4, 2003 + 4, 122 + 4))
c.save(OUT)
c.resize((c.width * 3, c.height * 3), Image.LANCZOS).save(
    '/opt/data/.tmp_ppt/unicom_logo_big.png')
print('logo 已抠出', c.size, '→', OUT)
