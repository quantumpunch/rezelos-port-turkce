"""Builds the Android app into release/:

  Rezelos-Turkce-Android.apk       42 MB, the app; it asks once for the media file
  rezelos-veri.dat                 2.1 GB, that file
  Rezelos-Turkce-Android-tek.apk   2.1 GB, with --tek: both in one. Phones take minutes to install it, and every update is as large.
                                   The same app: either installs over the other. It has to stay under 2^31 bytes, the most some
                                   phones, tools and GitHub take (viewer/tools/build_mobile.py VOICE_KBPS)

    npm run build                                                            in viewer/, when viewer/src changed
    .venv/Scripts/python.exe -I -B -X utf8 viewer/tools/build_mobile.py      the files that go in (release/_mobil)
    .venv/Scripts/python.exe -I -B -X utf8 android/derle.py [--tek] [--test]

No Gradle: the Android SDK's own tools (build-tools 34.0.0 and platform android-34, in --sdk or ANDROID_HOME) and a JDK 17
(--jdk or JAVA_HOME). The app is signed with android/imza.jks, made on the first run. KEEP IT with its password, imza.txt: a
phone takes an update only from the same key, and without it the app must be removed first, its saves with it. Neither is in git.
--test: a debuggable copy (Rezelos-test.apk), whose page chrome://inspect can open.
"""
import argparse, glob, os, secrets, shutil, subprocess, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RELEASE = os.path.join(ROOT, 'release')
sys.path.insert(0, os.path.join(ROOT, 'viewer', 'tools'))
from build_mobile import small_parts
WORK = os.path.join(RELEASE, '_mobil', 'derleme')
ICON = '10101001b.jpg', (98, 40, 728, 670)            # the middle two thirds of the square show
KEY, SECRET = os.path.join(HERE, 'imza.jks'), os.path.join(HERE, 'imza.txt')


def run(*args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        sys.exit(f'{os.path.basename(str(args[0]))} failed:\n{(r.stdout + r.stderr)[-3000:]}')
    return r.stdout


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--sdk', default=os.environ.get('ANDROID_HOME', ''))
    a.add_argument('--jdk', default=os.environ.get('JAVA_HOME', ''))
    a.add_argument('--test', action='store_true')
    a.add_argument('--tek', action='store_true')
    a = a.parse_args()
    tools, jar = os.path.join(a.sdk, 'build-tools', '34.0.0'), os.path.join(a.sdk, 'platforms', 'android-34', 'android.jar')
    java = lambda n: os.path.join(a.jdk, 'bin', n + '.exe')
    # d8 and apksigner are java programs: run from their jars, their .bat files break on some paths
    jarred = lambda name, main: (java('java'), '-cp', os.path.join(tools, 'lib', name), main)
    for p, what in ((jar, 'the Android SDK (platform android-34): --sdk or ANDROID_HOME'), (os.path.join(tools, 'aapt2.exe'),
                    'the Android SDK (build-tools 34.0.0): --sdk or ANDROID_HOME'), (java('javac'), 'a JDK 17: --jdk or JAVA_HOME')):
        if not os.path.exists(p):
            sys.exit(f'{p} is not there. Needed: {what}')
    www, dat, build = small_parts()
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(os.path.join(WORK, 'assets'))
    os.makedirs(os.path.join(WORK, 'classes'))
    shutil.copytree(www, os.path.join(WORK, 'assets', 'www'))

    # the icon's picture is cut from one of the game's cards here, so that none of its art is among the sources
    from PIL import Image
    res = os.path.join(WORK, 'res')
    shutil.copytree(os.path.join(HERE, 'res'), res)
    os.makedirs(os.path.join(res, 'drawable-nodpi'))
    with Image.open(os.path.join(ROOT, 'viewer', 'public', 'gallery', 'card', ICON[0])) as im:
        im.convert('RGB').crop(ICON[1]).resize((432, 432), Image.LANCZOS).save(os.path.join(res, 'drawable-nodpi', 'icon_front.png'))
    run(os.path.join(tools, 'aapt2.exe'), 'compile', '--dir', res, '-o', os.path.join(WORK, 'res.zip'))
    apk = os.path.join(WORK, 'app.apk')
    now = time.localtime()
    run(os.path.join(tools, 'aapt2.exe'), 'link', '-I', jar, '--manifest', os.path.join(HERE, 'AndroidManifest.xml'), '-A', os.path.join(WORK, 'assets'),
        '--min-sdk-version', 26, '--target-sdk-version', 34, '--version-code', build, '--version-name', time.strftime('%Y.%m.%d', now),
        *(['--debug-mode'] if a.test else []), '-o', apk, os.path.join(WORK, 'res.zip'))
    run(java('javac'), '-encoding', 'UTF-8', '-source', '11', '-target', '11', '-Xlint:-options', '-classpath', jar, '-d', os.path.join(WORK, 'classes'),
        *glob.glob(os.path.join(HERE, 'src', '**', '*.java'), recursive=True))
    run(*jarred('d8.jar', 'com.android.tools.r8.D8'), '--release', '--min-api', 26, '--lib', jar, '--output', WORK,
        *glob.glob(os.path.join(WORK, 'classes', '**', '*.class'), recursive=True))
    with zipfile.ZipFile(apk, 'a', zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(WORK, 'classes.dex'), 'classes.dex')
    aligned = os.path.join(WORK, 'aligned.apk')
    run(os.path.join(tools, 'zipalign.exe'), '-f', 4, apk, aligned)

    if a.tek:
        # put behind the aligned entries as they are in the .dat, whose compressed bytes are copied; zipalign would not take a file
        # this large, and nothing here needs aligning (PackFile reads at any offset)
        with zipfile.ZipFile(dat) as media, zipfile.ZipFile(aligned, 'a', allowZip64=False) as z:
            for e in media.infolist():
                z.writestr(zipfile.ZipInfo('veri/' + e.filename, e.date_time), media.read(e), e.compress_type)

    if not os.path.exists(KEY):
        with open(SECRET, 'w', encoding='ascii') as f:
            f.write(secrets.token_urlsafe(24))
        password = open(SECRET, encoding='ascii').read()
        run(java('keytool'), '-genkeypair', '-keystore', KEY, '-storepass', password, '-keypass', password, '-alias', 'rezelos', '-keyalg', 'RSA',
            '-keysize', 3072, '-validity', 20000, '-dname', 'CN=rezelos-port')
        print('a new signing key: android/imza.jks (keep it with android/imza.txt)')
    out = os.path.join(RELEASE, 'Rezelos-test.apk' if a.test else 'Rezelos-Turkce-Android' + ('-tek' if a.tek else '') + '.apk')
    sign = jarred('apksigner.jar', 'com.android.apksigner.ApkSignerTool')
    run(*sign, 'sign', '--ks', KEY, '--ks-pass', 'file:' + SECRET, '--v4-signing-enabled', 'false', '--out', out, aligned)
    run(*sign, 'verify', out)
    if os.path.getsize(out) >= 1 << 31:
        sys.exit(f'{out} is over 2 GiB: some phones will not install it')
    if not a.tek and not a.test:
        beside = os.path.join(RELEASE, 'rezelos-veri.dat')
        if os.path.exists(beside):
            os.remove(beside)
        os.link(dat, beside)                      # one copy on the disk, two names
    shutil.rmtree(WORK, ignore_errors=True)
    print(f'{os.path.relpath(out, ROOT)}: {os.path.getsize(out) / 1e6:.0f} MB')


if __name__ == '__main__':
    main()
