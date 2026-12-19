from types import SimpleNamespace as N
import sys,runpy, unittest
queue=[]
class Builder:
    def __init__(self, value):
        self.text=value if isinstance(value,str) else value.toString()
        self.span=None
        self.links=list(getattr(value,'links',[]))
    def getSpans(self,a,b,kind):
        assert kind=='android.text.style.ClickableSpan'
        return [s for s in self.links if s[0]<b and s[1]>a]
    def removeSpan(self,s):self.links.remove(s)
    def toString(self):return self.text
    def replace(self,a,b,s):
        x=self.text.encode('utf-16-le')
        self.text=(x[:2*a]+s.encode('utf-16-le')+x[2*b:]).decode('utf-16-le')
    def setSpan(self,span,i,j,flags):
        assert self.text.encode('utf-16-le')[2*i:2*j]==b'\xfc\xff'
        self.span,self.pos=span,i
    def getSpanStart(self,s):return self.pos if self.span is s else -1
class Field:
    def __init__(self,n):self.n=n
    def setAccessible(self,v):pass
    def get(self,obj):return getattr(obj,self.n)
    def set(self,obj,v):setattr(obj,self.n,v)
    setInt=set
class Obj(N):
    def getClass(self):return self
    def getDeclaredField(self,n):
        if not hasattr(self,n):raise ValueError(n)
        return Field(n)
    def getName(self):return self.cls
    def getSuperclass(self):return None
class Drawable:
    def __init__(self, *a):pass
    def setBounds(self,x,y,w,h):self.w,self.h=w,h
class ShapeDrawable(Drawable):
    def __init__(self,shape):self.shape=shape
    def getPaint(self):return self
    def setAntiAlias(self,v):self.aa=v
    def setFilterBitmap(self,v):self.filtered=v
    def setShader(self,v):self.shader=v
class Shader:
    def __init__(self,bitmap,x,y):self.bitmap=bitmap
    def setLocalMatrix(self,matrix):self.matrix=matrix
class Matrix:
    def setScale(self,x,y):self.scale=x,y
class Cell(Obj):
    cls='org.telegram.ui.Cells.AboutLinkCell'
    lastMaxWidth=456
    width=600
    force_fail=False
    def getWidth(self):return self.width
    def getMeasuredWidth(self):return self.width
    def getResources(self):return N(getDisplayMetrics=lambda:N(density=2.0))
    def invalidate(self):pass
    def requestLayout(self):
        if self.lastMaxWidth != -1 or self.force_fail:return
        self.lastMaxWidth=self.width-92
        sb=self.stringBuilder
        h=sb.span.h if sb.span else 40
        self.textLayout=N(getText=lambda:sb,getLineForOffset=lambda i:0,getLineBottom=lambda n:h,getLineTop=lambda n:0)
        self.h=h+76
    def getParent(self):return None
    def getHeight(self):return getattr(self,'h',0)
    def isAttachedToWindow(self):return True
classes={'java.lang.ref.WeakReference':lambda obj:N(get=lambda:obj),'android.graphics.drawable.BitmapDrawable':Drawable,'android.text.style.ImageSpan':lambda x:x,'android.text.SpannableStringBuilder':Builder,'java.lang.System':N(identityHashCode=id)}
sys.modules.update(base_plugin=N(BasePlugin=object,MethodHook=object),hook_utils=N(find_class=lambda cls:cls),java=N(jclass=lambda n:classes.get(n,n),cast=lambda t,x:x),android_utils=N(run_on_ui_thread=lambda fn,d=0:queue.append(fn)),ui=N())
classes.update({
    'java.lang.Class':N(forName=lambda name:name),
    'android.graphics.drawable.ShapeDrawable':ShapeDrawable,
    'android.graphics.drawable.shapes.RoundRectShape':lambda radii,a,b:radii,
    'android.graphics.Shader$TileMode':N(CLAMP=0),
    'android.graphics.BitmapShader':Shader,
    'android.graphics.Matrix':Matrix
})
sys.modules['java'].jarray=lambda t:list
sys.modules['java'].jfloat=float
sys.modules['ui.settings']=N(Header=N,Input=N,Text=N,Divider=N,Switch=N)
m=runpy.run_path('biomedia_014.plugin')
def flush():
    while queue:queue.pop(0)()
url='https://t.me/demo_channel/123'
post=('demo_channel','123')
bmp=N(getWidth=lambda:800,getHeight=lambda:500)
class Test(unittest.TestCase):
    def setUp(self):
        queue.clear()
        p=self.p=m['BioMedia']()
        self.settings={}
        p.get_setting=self.settings.get
        self.hooks={}
        p.hook_all_methods=lambda c,n,h:self.hooks.update({n:h})
        p.on_plugin_load()
        p.cache[post]=bmp
        self.profile=Obj(cls='org.telegram.ui.ProfileActivity',userInfo=Obj(about=url),userInfoRow=4,bioRow=-1)
        self.adapter=Obj(**{'this$0':self.profile})
        self.cell=Cell(parentFragment=self.profile,oldText=url,stringBuilder=Builder(url))
        self.old=self.cell.stringBuilder
    def bind(self,i=4):
        self.hooks['onBindViewHolder'].after_hooked_method(N(thisObject=self.adapter,args=[N(itemView=self.cell),i]))
    def test_links(self):
        for text in ['bm:DEMO_CHANNEL/123',url,'t.me/demo_channel/123?single']:
            self.assertEqual(m['link'](text)[0],post)
        for text in ['https://evil.t.me/demo_channel/123','bm:abcd/0','https://t.me/c/1123/4','https://t.me/abcd/2147483648','bm:abcd/12/33']:
            self.assertIsNone(m['link'](text)[0])
    def test_metadata(self):
        self.assertEqual(m['__author__'],'@Demon_In_Moscow')
        self.assertEqual(m['__id__'],'biomedia')
        self.assertEqual(m['__version__'],'0.14.0')
    def test_noninteractive_photo(self):
        prefix='@example 🦊 '
        text=prefix+url
        self.cell.oldText=self.cell.stringBuilder.text=self.profile.userInfo.about=text
        mention=(0,8,'mention')
        post_link=(m['units'](prefix),m['units'](text),'url')
        self.old.links=[mention,post_link]
        self.bind();flush()
        self.assertIsNotNone(self.cell.stringBuilder.span)
        self.assertEqual(self.cell.stringBuilder.links,[mention])
        self.assertEqual(self.old.links,[mention,post_link])
        self.assertEqual(self.profile.userInfo.about,text)
        self.assertEqual(self.cell.oldText,text)
        self.assertNotIn('onTouchEvent',self.hooks)
        self.assertNotIn('onClick',self.hooks)
        self.p.on_plugin_unload();flush()
        self.assertIs(self.cell.stringBuilder,self.old)
    def test_user_info(self):
        self.bind();flush()
        self.assertEqual(self.cell.stringBuilder.text,'\ufffc',self.p.events)
        self.assertIn('Разметка подтверждена',self.p.events[-1])
        self.assertEqual(self.profile.userInfo.about,url)
    def test_bio(self):
        self.profile.bioRow=6
        self.profile.userInfoRow=-1
        self.bind(6);flush()
        self.assertIsNotNone(self.cell.stringBuilder.span)
    def test_direct_and_rebind(self):
        self.hooks['setTextAndValue'].after_hooked_method(N(thisObject=self.cell,args=[url,'О себе',True,False]))
        self.bind();flush();first=self.cell.stringBuilder
        self.bind();flush()
        self.assertIsNotNone(first.span)
        self.assertIs(self.cell.stringBuilder,first)
        self.p.on_plugin_unload();flush()
        self.assertIs(self.cell.stringBuilder,self.old)
    def test_stale(self):
        self.bind()
        self.cell.stringBuilder=Builder('another')
        self.cell.oldText='another'
        flush()
        self.assertEqual(self.cell.stringBuilder.text,'another')
    def test_emoji(self):
        text='🦊 Привет\n'+url+' 🦌'
        self.cell.oldText=self.cell.stringBuilder.text=self.profile.userInfo.about=text
        self.bind();flush()
        self.assertEqual(self.cell.stringBuilder.text,'🦊 Привет\n\ufffc\n 🦌')
    def test_bad_layout(self):
        self.cell.force_fail=True
        self.bind();flush()
        self.assertIs(self.cell.stringBuilder,self.old)
        self.assertIn('Недостаточно места',self.p.events[-1])
    def test_channel(self):
        self.bind(1)
        self.hooks['setTextAndValue'].after_hooked_method(N(thisObject=self.cell,args=[url,None,True,True]))
        flush()
        self.assertIsNone(self.cell.stringBuilder.span)
    def test_cdn(self):
        for bad in ['https://evil.net/f','https://cdn4.telesco.pe.example.com/a','http://cdn4.telesco.pe/f','https://cdn4.telesco.pe:8000/f']:
            calls=[]
            def fake(url,limit):
                calls.append(url)
                return ('<a class="tgme_widget_message_photo_wrap" style="background-image:url('+bad+')">').encode()
            self.p.get=fake
            with self.assertRaises(ValueError):self.p.download(post)
            self.assertEqual(len(calls),1)
    def test_failure(self):
        self.p.cache.clear()
        self.p.start=lambda post:self.p.worker(post,self.p.generation)
        self.p.get=lambda url,limit:b'<p>post unavailable</p>'
        self.bind();flush()
        self.assertIs(self.cell.stringBuilder,self.old)
        self.assertFalse(self.p.cells)
    def test_width(self):
        self.cell.width=0
        self.bind()
        queue.pop(0)()
        self.cell.width=500
        self.cell.lastMaxWidth=408
        flush()
        self.assertEqual(self.cell.stringBuilder.span.w,407)

    def test_default_and_upgrade(self):
        field=next(r for r in self.p.create_settings() if getattr(r,'key',None)==m['TEST_KEY'])
        self.assertEqual(field.default,'https://t.me/wallpapers/5882')
        saved={'test_post':url}
        self.p.get_setting=saved.get
        calls=[]
        self.p.start=lambda p,manual:calls.append((p,manual))
        self.p.test_post(None)
        self.assertEqual(calls,[(('wallpapers','5882'),True)])
        saved[field.key]='bm:example/123'
        self.p.test_post(None)
        self.assertEqual(calls[-1],(('example','123'),True))
    def test_guide(self):
        guide=self.p.create_settings()[1].create_sub_fragment()
        for example in guide[1].text.splitlines():
            self.assertEqual(m['link'](example)[0],('wallpapers','5882'))
        notes=' '.join(s.text for s in guide)
        for token in ['16 Мп','4 МиБ','300 × 220 dp','1200 × 900','JPG','PNG']:
            self.assertIn(token, notes)
    def test_no_old_reference(self):
        from pathlib import Path
        self.assertNotIn(post[0],Path('biomedia_014.plugin').read_text().lower())

    def test_portrait_with_caption(self):
        self.cell.width=1440
        self.cell.lastMaxWidth=1268
        self.cell.getResources=lambda:N(getDisplayMetrics=lambda:N(density=3.73))
        self.p.cache[post]=N(getWidth=lambda:720,getHeight=lambda:1280)
        self.cell.oldText=self.cell.stringBuilder.text=self.profile.userInfo.about='а текст вместе с фоткой....\n'+url
        self.bind();flush()
        d=self.cell.stringBuilder.span
        self.assertEqual(self.cell.stringBuilder.text,'а текст вместе с фоткой....\n\ufffc')
        self.assertEqual((d.w,d.h),(1267,2252))
        self.assertEqual(d.shape,[16*3.73]*8)
        self.assertTrue(d.aa and d.filtered)
        self.assertEqual(d.shader.matrix.scale,(1267/720,2252/1280))
        self.assertIn('Разметка подтверждена',self.p.events[-1])

    def test_resize(self):
        self.bind();flush()
        self.cell.width=1000
        self.cell.lastMaxWidth=908
        hook=self.hooks['onMeasure']
        hook.after_hooked_method(N(thisObject=self.cell))
        hook.after_hooked_method(N(thisObject=self.cell))
        self.assertEqual(len(queue),1)
        flush()
        self.assertEqual(self.cell.stringBuilder.span.w,907)
        hook.after_hooked_method(N(thisObject=self.cell))
        self.assertFalse(queue)
        self.p.on_plugin_unload();flush()
        self.assertIs(self.cell.stringBuilder,self.old)

    def test_compact_round(self):
        self.settings[m['WIDE_KEY']]=False
        self.p.cache[post]=N(getWidth=lambda:720,getHeight=lambda:1280)
        self.bind();flush()
        d=self.cell.stringBuilder.span
        self.assertEqual((d.w,d.h),(247,440))
        self.assertIsInstance(d,ShapeDrawable)

    def test_square_corners(self):
        self.settings[m['ROUND_KEY']]=False
        self.bind();flush()
        self.assertIs(type(self.cell.stringBuilder.span),Drawable)
        self.assertEqual(self.cell.stringBuilder.span.w,455)

    def test_shader_fallback(self):
        k='android.graphics.BitmapShader'
        old=classes.pop(k)
        try:
            self.bind();flush()
            self.assertIs(type(self.cell.stringBuilder.span),Drawable)
            self.assertTrue(any('без скругления' in event for event in self.p.events))
        finally:classes[k]=old

    def test_valid_aspects(self):
        for w,h in [(720,1280),(1080,1920),(1000,1000),(1600,900),(600,2400)]:
            for available in (200,1024,1267,2488):
                x,y=m['fit'](w,h,available,3)
                self.assertEqual(x,available)
                self.assertLessEqual(abs(y-x*h/w),0.501)
        self.assertEqual(m['fit'](100,10000,1000,3),(40,4000))

    def test_decode(self):
        for size in [(720,1280),(1080,1920),(1280,720)]:
            self.assertEqual(m['sample_size'](*size),1)
        self.assertEqual(m['sample_size'](4000,4000),4)
        self.assertEqual(m['sample_size'](2160,3840),2)

    def test_switches(self):
        settings={t.key:t.default for t in self.p.create_settings() if hasattr(t,'key')}
        self.assertIs(settings[m['ROUND_KEY']],True)
        self.assertIs(settings[m['WIDE_KEY']],True)
    def test_change_when_reusing_cell(self):
        self.p.cache[post]=N(getWidth=lambda:720,getHeight=lambda:1280)
        self.cell.lastMaxWidth=508
        self.bind();flush()
        self.assertEqual(self.cell.stringBuilder.span.w,507)
        self.settings[m['WIDE_KEY']]=False
        self.settings[m['ROUND_KEY']]=False
        self.bind();flush()
        self.assertEqual(self.cell.stringBuilder.span.w,247)
        self.assertIs(type(self.cell.stringBuilder.span),Drawable)
        self.settings.clear()
        self.bind();flush()
        self.assertEqual(self.cell.stringBuilder.span.w,507)
        self.assertIsInstance(self.cell.stringBuilder.span,ShapeDrawable)
if __name__=='__main__':unittest.main()
