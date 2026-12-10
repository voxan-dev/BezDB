"""Downloads every patch note page linked from wildstar.fandom.com/wiki/Patch_notes.
Usage: fetch.py pages.json index.json  (index.json = wikitext of the overview page, lists patches without a page too)"""
import json, urllib.request, urllib.parse, sys, time
API="https://wildstar.fandom.com/api.php"
def get(params):
    params["format"]="json"; params["formatversion"]="2"
    req=urllib.request.Request(API+"?"+urllib.parse.urlencode(params), headers={"User-Agent":"patchnotes-archiver/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=60))
l=get({"action":"parse","page":"Patch_notes","prop":"links|wikitext"})
json.dump(l["parse"]["wikitext"],open(sys.argv[2] if len(sys.argv)>2 else "index.json","w"))

titles=[x["title"] for x in l["parse"]["links"] if x.get("exists") and x["title"].startswith("Patch")]
out={}
for i in range(0,len(titles),50):
    r=get({"action":"query","prop":"revisions","rvprop":"content|timestamp|ids","rvslots":"main","redirects":"1","titles":"|".join(titles[i:i+50])})
    for p in r["query"]["pages"]:
        if "revisions" in p:
            rv=p["revisions"][0]
            out[p["title"]]={"pageid":p["pageid"],"revid":rv["revid"],"timestamp":rv["timestamp"],"wikitext":rv["slots"]["main"]["content"]}
    time.sleep(1)
json.dump(out,open(sys.argv[1] if len(sys.argv)>1 else "pages.json","w"),indent=1)
print(len(titles),len(out))
