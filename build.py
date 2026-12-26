"""Build CrossDesk RightAlt from Java sources and the pinned original ARM64 library.
Requires Python 3.10+, JDK 17, Android SDK platform 36.1 and Build Tools 36.
"""
import argparse, hashlib, json, os, subprocess, sys, zipfile, tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "apps/android/app/src/main"
JAVA_PKG = "cn.crossdesk.mobile"
APP_ID = JAVA_PKG + ".rightalt"
VERSION = "1.7.13-4"
BASE_HASH = "40725395e13e0e3d80a4c045364f94ffd35e1705eb096831e72cfc6471c90e21"
NATIVE = "lib/arm64-v8a/libcrossdesk_android.so"
HOME = "https://github.com/qianprice/CrossDesk-RightAlt"
def run(*args):
    subprocess.run([str(x) for x in args], check=True)

def build(opts, temp):
    if hashlib.sha256(opts.base.read_bytes()).hexdigest() != BASE_HASH:
        raise ValueError("Unexpected base APK. Use the exact upstream release listed in README.md.")
    bt = opts.tools.resolve()
    jar = opts.platform.resolve()
    jdk = Path(os.environ["JAVA_HOME"]) / "bin"
    suffix = ".exe" if os.name == "nt" else ""
    java, javac = (jdk/(name+suffix) for name in ["java","javac"])
    aapt, align = (bt/(name+suffix) for name in ["aapt2","zipalign"])
    signer = bt/"lib"/"apksigner.jar"
    run(java, "-jar", signer, "verify", opts.base)
    generated, classes, dex = [temp/x for x in ("generated","classes","dex")]
    for p in (generated, classes, dex):
        p.mkdir()
    run(sys.executable, ROOT/"scripts/generate_mobile_cursors.py", "android", temp/"cursor")
    resfiles = []
    for index, res in enumerate([SRC/"res",temp/"cursor"]):
        out = temp/f"compiled{index}.zip"
        run(aapt,"compile","--dir",res,"-o",out)
        resfiles.append(out)
    manifest = (SRC/"AndroidManifest.xml").read_text(encoding="utf-8")
    manifest = manifest.replace("<manifest ", f'<manifest package="{JAVA_PKG}" ', 1)
    manifest = manifest.replace('android:name=".',f'android:name="{JAVA_PKG}.')
    mf = temp/"AndroidManifest.xml"
    mf.write_text(manifest,encoding="utf-8")
    linked = temp/"resources.apk"
    run(aapt,"link","-o",linked,"-I",jar,"--manifest",mf,"--java",generated,
        "--min-sdk-version","26","--target-sdk-version","36","--version-code","16",
        "--version-name",VERSION,"--rename-manifest-package",APP_ID,*resfiles)
    (generated/"BuildConfig.java").write_text(
        'package '+JAVA_PKG+';\npublic final class BuildConfig { public static final String VERSION_NAME="'+VERSION+'"; }\n',
        encoding="utf-8")
    sources = sorted((SRC/"java").rglob("*.java")) + sorted(generated.rglob("*.java"))
    run(javac,"-encoding","UTF-8","-source","17","-target","17","-classpath",jar,
        "-g:source,lines","-d",classes,*sources)
    archive = temp/"classes.jar"
    with zipfile.ZipFile(archive,"w") as z:
        for cl in sorted(classes.rglob("*.class")):
            z.write(cl, cl.relative_to(classes).as_posix())
    run(java,"-Xmx2g","-cp",bt/"lib/d8.jar","com.android.tools.r8.D8",
        "--release","--lib",jar,"--min-api","26","--output",dex,archive)
    with zipfile.ZipFile(opts.base) as upstream, zipfile.ZipFile(linked,"a") as target:
        for name in upstream.namelist():
            if not (name.startswith("assets/") or name == NATIVE):
                continue
            data = upstream.read(name)
            if name == "assets/SourceMetadata.json":
                meta = json.loads(data)
                meta.update(isModified=True,upstreamSourceURL=meta["sourceURL"],sourceURL=HOME,
                            buildInstructionsURL=HOME+"#build",modification="Right Alt for Android physical keyboards on Windows, 2026-12-26")
                data = json.dumps(meta,ensure_ascii=False,indent=2).encode()
            target.writestr(name,data,zipfile.ZIP_STORED if name==NATIVE else zipfile.ZIP_DEFLATED)
        for d in sorted(dex.glob("*.dex")):
            target.write(d,d.name,zipfile.ZIP_DEFLATED)
    aligned = temp/"aligned.apk"
    run(align,"-P","16","-f","4",linked,aligned)
    run(java,"-jar",signer,"sign","--ks",opts.keystore,"--ks-pass","env:ALT_STOREPASS",
        "--ks-key-alias","rightalt","--out",opts.output,aligned)
    run(java,"-jar",signer,"verify","--verbose","--print-certs",opts.output)
    run(align,"-c","-P","16","4",opts.output)
    with zipfile.ZipFile(opts.base) as original, zipfile.ZipFile(opts.output) as apk:
        assert apk.read(NATIVE)==original.read(NATIVE) and apk.testzip() is None
    print(opts.output.name,hashlib.sha256(opts.output.read_bytes()).hexdigest())

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for opt in ("base","tools","platform","keystore","output"):
        p.add_argument("--"+opt,required=True,type=Path)
    opts = p.parse_args()
    with tempfile.TemporaryDirectory(prefix="android-",dir=opts.output.resolve().parent) as folder:
        build(opts,Path(folder))

