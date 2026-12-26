"""Run the actual keyboard state machine on JDK 17 with a tiny Android event fixture."""
import os, subprocess, sys, tempfile
from pathlib import Path
root = Path(__file__).resolve().parent
sources = root / "apps/android/app/src/main/java/cn/crossdesk/mobile"
jdk = Path(os.environ["JAVA_HOME"]) / "bin"
jar = Path(sys.argv[1]).resolve()
mocks = {
"android/view/KeyEvent.java": """
package android.view;
public class KeyEvent {
    int key, repeat, device, scan, flags;
    public KeyEvent scan(int s){scan=s;return this;}
    public KeyEvent soft(){flags=2;return this;}
    public int getFlags(){return flags;}
    public int getScanCode(){return scan;}
    public KeyEvent(int key,int repeat,int device){this.key=key;this.repeat=repeat;this.device=device;}
    public int getKeyCode(){return key;}
    public int getDeviceId(){return device;}
    public int getRepeatCount(){return repeat;}
    public boolean isCtrlPressed(){return false;}
    public boolean isAltPressed(){return key==57||key==58;}
    public boolean isMetaPressed(){return false;}
    public boolean isShiftPressed(){return false;}
    public int getUnicodeChar(){return 0;}
    public int getUnicodeChar(int m){return 0;}
    public int getMetaState(){return 0;}
}
""",
"android/view/InputDevice.java": "package android.view; public class InputDevice {}",
"android/view/KeyCharacterMap.java": "package android.view; public class KeyCharacterMap {}",
"AltTest.java": """
package cn.crossdesk.mobile;
import android.view.KeyEvent;
import java.util.ArrayList;
public class AltTest {
    static final ArrayList<Integer> sent = new ArrayList<>();
    static final RemotePhysicalKeyboard kb = new RemotePhysicalKeyboard(
        (code,down)->sent.add(down?code:-code), text->{throw new AssertionError(text);});
    static final int L=57,R=58,SPACE=62,CAPS=115;
    static void press(int key,int repeats,boolean hardware,int device) {
        if (!kb.down(new KeyEvent(key,repeats,device),hardware,true,true,false,false,
            code->key!=R||code==18)) throw new AssertionError("Unexpected routing");
    }
    static void down(int key){press(key,0,true,1);}
    static void up(int key){kb.up(1,key);}
    static void check(String test,Integer... codes){
        if(!sent.equals(java.util.Arrays.asList(codes)) || kb.hasShortcutModifier())throw new AssertionError(test+sent);
        System.out.println("PASS "+test+" "+sent);sent.clear();
    }
    public static void main(String[] args) {
        kb.setWindowsHost(true);
        down(R); for(int n=1;n<=60;n++)press(R,n,true,1);
        if(!kb.hasShortcutModifier()||!kb.isHeld(18))throw new AssertionError("modifier");
        up(R);check("long right alt, no repeat",165,-165);
        down(L);up(L);check("left alt unchanged",18,-18);
        down(R);down(SPACE);up(SPACE);up(R);check("right alt + space",165,32,-32,-165);
        down(L);down(R);up(L);if(!kb.isHeld(18))throw new AssertionError("early up");up(R);
        check("both sides independently",18,165,-18,-165);
        down(R);kb.releaseAll();up(R);check("focus loss",165,-165);
        down(R);kb.releaseDevice(1);check("disconnect",165,-165);
        down(R);press(R,0,true,2);up(R);kb.up(2,R);check("two keyboards",165,-165);
        kb.setAltCapsAsAltTab(true);down(R);down(CAPS);up(CAPS);up(R);
        check("alt + caps lock option",165,9,-9,-165);
        press(R,0,false,1);up(R);check("keyboard cover reported virtual",165,-165);
        kb.down(new KeyEvent(R,0,1).soft(),false,false,false,false,code->true);
        up(R);check("software keyboard unchanged",18,-18);
        kb.down(new KeyEvent(L,0,1).scan(100),true,false,false,false,code->true);
        up(L);check("right scan despite generic Alt",165,-165);
        kb.down(new KeyEvent(0,0,1).scan(100),false,false,false,false,code->true);
        up(0);check("unknown key with right scan",165,-165);
        kb.down(new KeyEvent(L,0,1).scan(56),true,false,false,false,code->true);
        up(L);check("left scan unchanged",18,-18);
        down(138);up(138);check("F8 off by default",119,-119);
        kb.setF8AsRightAlt(true);down(138);up(138);check("F8 option",165,-165);
        down(R);down(138);up(R);up(138);check("shared ownership",165,-165);
        kb.setF8AsRightAlt(false);
        down(R);kb.setWindowsHost(false);up(R);check("host change cleanup",165,-165);
        down(R);up(R);check("other platform unchanged",18,-18);
    }
}
"""}
with tempfile.TemporaryDirectory() as w:
    p=Path(w)
    def run(*args):
        subprocess.run([str(x) for x in args],cwd=p,check=True)
    run(jdk/"javac","-encoding","UTF-8","-cp",jar,"-d",p,sources/"KeyMap.java",sources/"RemotePhysicalKeyboard.java")
    for name,body in mocks.items():
        (p/name).parent.mkdir(parents=True,exist_ok=True)
        (p/name).write_text(body,encoding="utf-8")
    run(jdk/"javac","-encoding","UTF-8","-cp",p,"-d",p,*mocks)
    run(jdk/"java","-cp",p,"cn.crossdesk.mobile.AltTest")

