# WKE handbook

The editable guides live in [docs/en](../docs/en/) and [docs/zh_CN](../docs/zh_CN/). The first example comes from the repository READMEs. Both API indexes come from [the x64 header](../include/wke.h). Update the groups in build.py if you add a new family of functions.

From the repository root, use an x64 Native Tools Command Prompt for VS 2022 and Python 3.10+. The optional capture step needs pywin32, Pillow and a 96 DPI Windows desktop. It opens the sample, clicks its button and captures only that application's client area.

~~~bat
examples\hello\build.cmd
python -B site\capture.py
python -B site\build.py
python -B site\check.py
~~~

For a documentation-only build you can reuse the published counter.png in build/handbook. The build and checks produce no tracked artifacts. Publish the contents of build/handbook, including .nojekyll, to the root of the gh-pages branch. Keep temporary build files, private screenshots and logs out of both branches.

The Pages branch holds the curated example images. Keep `zionjs.png` and `ztrayit.png` in both the handbook root (English) and `zh/` (Simplified Chinese). Use the Win98 main view from the ZionJS gallery and the corresponding ZTrayIt `docs/images/{en,zh}/shot_options.png`. Both READMEs link directly to these PNGs.
