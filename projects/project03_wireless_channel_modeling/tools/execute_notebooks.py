"""Execute ordinary Python code cells in isolated process namespaces.
Not a substitute for Jupyter kernel execution; notebook JSON is schema-checked separately.
Captures actual stdout and Matplotlib PNG displays with valid notebook outputs.
"""
import base64,contextlib,io,json,os,pathlib,sys,traceback
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=pathlib.Path(__file__).resolve().parents[1]
os.chdir(ROOT);sys.path.insert(0,str(ROOT))
plt.rcParams.update({"figure.dpi":110,"axes.grid":True,"grid.alpha":.18,"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
summary=[]
for p in sorted((ROOT/"notebooks").glob("*.ipynb")):
    nb=json.loads(p.read_text());scope={"__name__":"__main__"};count=0;figs=0
    for cell in nb["cells"]:
        if cell["cell_type"]!="code":continue
        count+=1;stdout=io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exec(compile("".join(cell["source"]),f"{p.name}:cell{count}","exec"),scope)
        outputs=[]
        if stdout.getvalue():outputs.append({"output_type":"stream","name":"stdout","text":stdout.getvalue().splitlines(keepends=True)})
        for fignum in list(plt.get_fignums()):
            fig=plt.figure(fignum);buf=io.BytesIO();fig.savefig(buf,format="png",bbox_inches="tight",facecolor="white")
            outputs.append({"output_type":"display_data","data":{"image/png":base64.b64encode(buf.getvalue()).decode(),"text/plain":["Matplotlib figure"]},"metadata":{}})
            plt.close(fig);figs+=1
        cell["outputs"]=outputs;cell["execution_count"]=count
    p.write_text(json.dumps(nb,indent=1,ensure_ascii=False)+"\n")
    print(f"PASS {p.name}: {count} code cells; {figs} figures",flush=True);summary.append({"notebook":p.name,"code_cells":count,"figures":figs})
(ROOT/"results"/"notebook_execution.json").write_text(json.dumps(summary,indent=2))
