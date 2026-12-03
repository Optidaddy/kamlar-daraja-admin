# Kamlar Daraja Sole-Admin Favicon Codes

## 1. HTML `<head>` Tags (`templates/index.html`)
```html
<link rel="icon" type="image/svg+xml" href="/static/favicon.svg" />
<link rel="alternate icon" type="image/x-icon" href="/static/favicon.ico" />
<meta name="theme-color" content="#18110C" />
```

## 2. Inline Data-URI Favicon (Zero External File Needed)
```html
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect x='3' y='3' width='58' height='58' rx='15' fill='%2318110C' stroke='%23D99B26' stroke-width='3'/%3E%3Cpath d='M17 15V49M35 15L20.5 32L35 49' stroke='%23C85A32' stroke-width='5.2' stroke-linecap='round' stroke-linejoin='round' fill='none'/%3E%3Cpath d='M35 41L42 33L47 36L53 23' stroke='%231E9E4A' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round' fill='none'/%3E%3Ccircle cx='48' cy='16' r='4' fill='%23D99B26'/%3E%3C/svg%3E" />
```

## 3. FastAPI Route (`app.py`)
```python
from fastapi.responses import FileResponse

@app.get("/favicon.ico", include_in_schema=False)
def favicon_ico():
    ico_path = os.path.join(STATIC_DIR, "favicon.ico")
    if os.path.exists(ico_path):
        return FileResponse(ico_path, media_type="image/x-icon")
    return FileResponse(os.path.join(STATIC_DIR, "favicon.svg"), media_type="image/svg+xml")
```
