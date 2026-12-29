"""Six standalone utility tabs; standard-library Tkinter desktop interface."""
from dataclasses import asdict
from decimal import Decimal
import sys
from . import UNITS, units_for, convert, duct_size, pipe_size, electrical_load, lighting_estimate, boq_price, BOQLine

def _format(value):
    if value is None:
        return "Not entered"
    if isinstance(value, float):
        return f"{value:,.8g}"
    if isinstance(value, Decimal):
        return format(value,"f")
    return str(value)

def launch():
    try:
        import tkinter as tk
        from tkinter import ttk
        root = tk.Tk()
    except (ImportError, RuntimeError) as exc:
        print(f"Desktop interface unavailable: {exc}. Use 'python -m mep_toolbox --help'.",file=sys.stderr)
        return 2
    except Exception as exc:
        # Tk can be installed on a headless computer but cannot initialize a display.
        print(f"Desktop interface could not start: {exc}. Use the CLI instead.",file=sys.stderr)
        return 2
    root.title("MEP Toolbox | Engineering estimates")
    root.geometry("940x690")
    root.minsize(750,580)
    root.configure(bg="#eef3f5")
    style=ttk.Style(root)
    if "clam" in style.theme_names():style.theme_use("clam")
    style.configure("TFrame",background="#ffffff")
    style.configure("TLabel",background="#ffffff",foreground="#1f3440",font=("Segoe UI",11))
    style.configure("TNotebook",background="#eef3f5",borderwidth=0)
    style.configure("TNotebook.Tab",padding=(12,9),font=("Segoe UI",10))
    style.configure("Title.TLabel",font=("Segoe UI",17,"bold"),foreground="#123f4b")
    style.configure("Muted.TLabel",foreground="#48636d",font=("Segoe UI",10))
    style.configure("Accent.TButton",background="#1e726c",foreground="white",font=("Segoe UI",11,"bold"),padding=8)
    style.map("Accent.TButton",background=[("active","#165b56")])
    style.configure("TButton",padding=6,font=("Segoe UI",10))
    style.configure("Treeview",rowheight=26,font=("Segoe UI",10))
    style.configure("Treeview.Heading",font=("Segoe UI",10,"bold"))
    bar=tk.Frame(root,bg="#173c4c",height=68)
    bar.pack(fill="x");bar.pack_propagate(False)
    tk.Label(bar,text="MEP TOOLBOX",font=("Segoe UI",22,"bold"),bg="#173c4c",fg="white").pack(side="left",padx=22)
    tk.Label(bar,text="Six offline estimating tools",font=("Segoe UI",12),bg="#173c4c",fg="#bfe5db").pack(side="right",padx=22)
    tabs=ttk.Notebook(root);tabs.pack(fill="both",expand=True,padx=14,pady=12)
    disclaimer=tk.Label(root,text="Preliminary estimates only. Verify engineering inputs, standards, product data and project requirements.",bg="#eef3f5",fg="#5a4840",font=("Segoe UI",10),wraplength=850)
    disclaimer.pack(fill="x",padx=16,pady=(0,10))
    def tab(name,title,desc):
        p=ttk.Frame(tabs,padding=20);tabs.add(p,text=name)
        ttk.Label(p,text=title,style="Title.TLabel").pack(anchor="w")
        ttk.Label(p,text=desc,style="Muted.TLabel",wraplength=820,justify="left").pack(anchor="w",pady=(4,16),fill="x")
        return p
    def output_box(parent, height=8):
        text=tk.Text(parent,height=height,wrap="word",bg="#f3f8f8",fg="#18373e",font=("Consolas",11),padx=12,pady=10,relief="flat",borderwidth=0,state="disabled")
        text.pack(fill="both",expand=True,pady=(9,0))
        return text
    def show(out,txt,error=False):
        out.configure(state="normal",fg="#ab3a32" if error else "#18373e")
        out.delete("1.0","end");out.insert("1.0",txt);out.configure(state="disabled")
    def copy_text(out):
        val=out.get("1.0","end-1c")
        root.clipboard_clear();root.clipboard_append(val)
    def form_tab(name,title,description,fields,calculate,labels,note):
        page=tab(name,title,description);form=ttk.Frame(page);form.pack(anchor="nw",fill="x")
        variables={}
        for row,(label,key,default,choices) in enumerate(fields):
            ttk.Label(form,text=label).grid(row=row,column=0,sticky="w",pady=4,padx=(0,15))
            v=tk.StringVar(value=str(default));variables[key]=v
            if choices:
                w=ttk.Combobox(form,textvariable=v,values=choices,state="readonly",width=27)
            else:
                w=ttk.Entry(form,textvariable=v,width=30)
            w.grid(row=row,column=1,sticky="w",pady=4)
        actions=ttk.Frame(page);actions.pack(anchor="w",pady=(11,3))
        out=output_box(page)
        def run():
            try:
                values={k:v.get().strip() for k,v in variables.items()}
                result=asdict(calculate(values))
                show(out,"\n".join(f"{labels.get(k,k.replace('_',' ').title())}: {_format(val)}" for k,val in result.items())+"\n\n"+note)
            except (ValueError,ArithmeticError) as ex:show(out,f"Input error: {ex}",True)
        def reset():
            for _,key,default,_ in fields:variables[key].set(str(default))
            show(out,"Enter the project inputs or use the example defaults, then Calculate.")
        ttk.Button(actions,text="Calculate",style="Accent.TButton",command=run).pack(side="left",padx=(0,8))
        ttk.Button(actions,text="Reset example",command=reset).pack(side="left",padx=8)
        ttk.Button(actions,text="Copy result",command=lambda:copy_text(out)).pack(side="left",padx=8)
        show(out,"Enter the project inputs or use the example defaults, then Calculate.")

    # 1. Units. Explicit categories prevent mismatching dimensions.
    page=tab("Unit converter","Unit converter","Select a quantity category and explicit source/target units. Absolute and differential temperatures are separate; US and imperial gallons are not interchangeable.")
    form=ttk.Frame(page);form.pack(fill="x",anchor="w")
    categories=tuple(dict.fromkeys(u.dimension for u in UNITS.values()))
    category=tk.StringVar(value="flow");value=tk.StringVar(value="1000");src=tk.StringVar(value="cfm");dst=tk.StringVar(value="m3/h")
    controls=[]
    for row,(label,var,choices) in enumerate([("Quantity category",category,categories),("Value",value,None),("From",src,units_for("flow")),("To",dst,units_for("flow"))]):
        ttk.Label(form,text=label).grid(row=row,column=0,sticky="w",pady=6,padx=(0,15))
        w=ttk.Combobox(form,textvariable=var,values=choices,state="readonly",width=29) if choices else ttk.Entry(form,textvariable=var,width=32)
        w.grid(row=row,column=1,sticky="w",pady=6);controls.append(w)
    def update_units(*_):
        names=units_for(category.get())
        controls[2]["values"]=names;controls[3]["values"]=names
        src.set(names[0]);dst.set(names[1] if len(names)>1 else names[0])
    category.trace_add("write",update_units)
    actions=ttk.Frame(page);actions.pack(anchor="w",pady=10)
    out=output_box(page)
    def do_convert():
        try:
            result=convert(value.get(),src.get(),dst.get())
            show(out,f"{value.get()} {src.get()} = {_format(result)} {dst.get()}\n\nDimension: {category.get()}\nFactors are SI-based; results displayed to 8 significant digits.")
        except ValueError as ex:show(out,f"Input error: {ex}",True)
    def swap():
        a,b=src.get(),dst.get();src.set(b);dst.set(a);do_convert()
    ttk.Button(actions,text="Convert",style="Accent.TButton",command=do_convert).pack(side="left",padx=(0,8))
    ttk.Button(actions,text="Swap units",command=swap).pack(side="left",padx=8)
    ttk.Button(actions,text="Copy result",command=lambda:copy_text(out)).pack(side="left",padx=8)
    show(out,"Enter a value and select compatible units.")

    # 2. Duct sizing
    form_tab("Duct sizing","Velocity-based duct sizing","Theoretical clear cross-section from Q = V × A. Choose an assumed design air velocity and rectangular aspect ratio. This is not a friction or acoustic sizing method.",
        [("Airflow","flow",2400,None),("Airflow unit","unit","m3/h",units_for("flow")),("Assumed velocity (m/s)","velocity",5,None),("Width / height ratio","ratio",2,None)],
        lambda v:duct_size(v["flow"],v["unit"],v["velocity"],v["ratio"]),
        {"flow_m3_s":"Airflow (m³/s)","area_m2":"Required clear area (m²)","round_internal_diameter_mm":"Round clear diameter (mm)","rectangular_width_mm":"Rectangular clear width (mm)","rectangular_height_mm":"Rectangular clear height (mm)","target_velocity_m_s":"Assumed velocity (m/s)"},
        "Round and rectangular results are alternative theoretical sizes. Verify actual internal dimensions, insulation, friction/ESP, noise, fittings, balancing and local requirements.")
    # 3. Pipe sizing
    form_tab("Pipe sizing","Velocity-based pipe bore","Theoretical internal bore from liquid flow and assumed velocity. Enter an actual internal diameter to check velocity; not a nominal-pipe or pressure-loss selector.",
        [("Liquid flow","flow",2,None),("Flow unit","unit","L/s",units_for("flow")),("Assumed velocity (m/s)","velocity",1.5,None),("Check actual bore (mm, optional)","bore",40,None)],
        lambda v:pipe_size(v["flow"],v["unit"],v["velocity"],v["bore"] or None),
        {"flow_m3_s":"Flow (m³/s)","area_m2":"Required clear area (m²)","theoretical_internal_diameter_mm":"Theoretical internal bore (mm)","target_velocity_m_s":"Assumed velocity (m/s)","checked_internal_diameter_mm":"Actual bore checked (mm)","checked_velocity_m_s":"Velocity in checked bore (m/s)"},
        "Use manufacturer actual inside diameter, not DN/NPS or nominal OD. Check pressure loss, material, temperature, duty, surge, cavitation and code separately.")
    # 4. electrical load
    form_tab("Electrical load","Connected and demand load","Enter real electrical input kW. Single phase uses supply voltage; balanced three phase uses line-to-line voltage. Demand factor and power factor are fractions.",
        [("Connected real load (kW)","kw",20,None),("Demand factor (0–1)","df",0.8,None),("Voltage (V)","voltage",400,None),("Power factor (>0–1)","pf",0.9,None),("Phase count","phase","3",("1","3"))],
        lambda v:electrical_load(v["kw"],v["df"],v["voltage"],v["pf"],v["phase"]),
        {"connected_kw":"Connected real power (kW)","demand_kw":"Demand real power (kW)","apparent_kva":"Apparent demand (kVA)","estimated_line_current_a":"Estimated line current (A)","phase":"Phase count","voltage_v":"Voltage (V)","power_factor":"Power factor"},
        "No cable, breaker, transformer, earthing or protective-device selection. Verify motor efficiency/inrush, harmonics, imbalance, demand rules and circuit protection separately.")
    # 5. lighting
    form_tab("Lighting estimate","Lumen-method lighting estimate","Use fixture output lumens (not lamp-only lumens), maintained target illuminance, and justified utilization/maintenance factors.",
        [("Room length (m)","length",10,None),("Room width (m)","width",8,None),("Target maintained lux","lux",300,None),("Luminaire output (lm/fixture)","lumens",3200,None),("Utilization factor (>0–1)","uf",0.7,None),("Maintenance factor (>0–1)","mf",0.8,None),("Power/fixture (W, optional)","watts",32,None)],
        lambda v:lighting_estimate(v["length"],v["width"],v["lux"],v["lumens"],v["uf"],v["mf"],v["watts"] or None),
        {"area_m2":"Room area (m²)","calculated_fixtures":"Unrounded fixture estimate","fixtures":"Fixture count (rounded up)","estimated_maintained_lux":"Estimated maintained average illuminance (lux)","connected_lighting_w":"Connected lighting (W)"},
        "Average estimate only. Check photometric layout, uniformity, glare, mounting, reflectances, emergency lighting and verified task lux requirements.")
    # 6. BOQ
    p=tab("BOQ & pricing","BOQ quantity and price","Enter multiple quantities and unit rates in a single currency. Each line and tax are rounded HALF_UP to 2 decimal places. Tax percentage is user-supplied.")
    top=ttk.Frame(p);top.pack(fill="x")
    desc=tk.StringVar(value="Example cable");unit=tk.StringVar(value="m");qty=tk.StringVar(value="125");rate=tk.StringVar(value="2.50");tax=tk.StringVar(value="0")
    for i,(lab,var,w) in enumerate([("Item description",desc,25),("Unit",unit,9),("Quantity",qty,12),("Rate",rate,12)]):
        ttk.Label(top,text=lab).grid(row=0,column=i,sticky="w",padx=(0,8))
        ttk.Entry(top,textvariable=var,width=w).grid(row=1,column=i,sticky="w",padx=(0,8),pady=5)
    container=ttk.Frame(p);container.pack(fill="both",expand=True,pady=(8,4))
    tree=ttk.Treeview(container,columns=("desc","unit","qty","rate","amount"),show="headings",height=5,selectmode="extended")
    for key,title,width in [("desc","Description",230),("unit","Unit",70),("qty","Quantity",100),("rate","Rate",100),("amount","Amount",110)]:
        tree.heading(key,text=title);tree.column(key,width=width,anchor="w" if key in ("desc","unit") else "e")
    sc=ttk.Scrollbar(container,orient="vertical",command=tree.yview);tree.configure(yscrollcommand=sc.set)
    tree.pack(side="left",fill="both",expand=True);sc.pack(side="right",fill="y")
    line_data={}
    action=ttk.Frame(p);action.pack(fill="x",pady=3)
    ttk.Label(action,text="Tax %").pack(side="left")
    ttk.Entry(action,textvariable=tax,width=10).pack(side="left",padx=7)
    out=output_box(p,height=5)
    def add():
        try:
            line=BOQLine(desc.get(),qty.get(),rate.get(),unit.get())
            item=boq_price([line]).items[0]
            key=tree.insert("","end",values=(item.description,item.unit,_format(item.quantity),_format(item.rate),_format(item.amount)))
            line_data[key]=line;desc.set("");qty.set("");rate.set("")
            total()
        except (ValueError,ArithmeticError) as ex:show(out,f"Input error: {ex}",True)
    def remove():
        for key in tree.selection():
            tree.delete(key);line_data.pop(key,None)
        if line_data:total()
        else:show(out,"No items. Add at least one BOQ line.")
    def total():
        try:
            r=boq_price(line_data.values(),tax.get())
            show(out,f"Items: {len(r.items)}\nSubtotal: {_format(r.subtotal)}\nTax ({_format(r.tax_percent)}%): {_format(r.tax_amount)}\nTotal: {_format(r.total)}\nSingle currency; tax applicability is not determined by this tool.")
        except (ValueError,ArithmeticError) as ex:show(out,f"Input error: {ex}",True)
    def export_csv():
        try:
            from tkinter import filedialog
            import csv
            r=boq_price(line_data.values(),tax.get())
            path=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV file","*.csv")])
            if not path:return
            # CSV injection protection for description and unit when opened by spreadsheet apps.
            def safe(value):return "'" + value if value.lstrip().startswith(("=","+","-","@")) else value
            with open(path,"w",newline="",encoding="utf-8-sig") as f:
                wr=csv.writer(f);wr.writerow(["Description","Unit","Quantity","Rate","Amount"])
                for row in r.items:wr.writerow([safe(row.description),safe(row.unit),row.quantity,row.rate,row.amount])
                wr.writerow(["Subtotal","","","",r.subtotal]);wr.writerow([f"Tax ({r.tax_percent}%)","","","",r.tax_amount]);wr.writerow(["Total","","","",r.total])
            total();show(out,out.get("1.0","end-1c")+"\nCSV exported.")
        except (ValueError,ArithmeticError,OSError) as ex:show(out,f"Export error: {ex}",True)
    ttk.Button(top,text="Add item",style="Accent.TButton",command=add).grid(row=1,column=4,sticky="w",padx=3)
    ttk.Button(action,text="Calculate totals",style="Accent.TButton",command=total).pack(side="left",padx=8)
    ttk.Button(action,text="Remove selected",command=remove).pack(side="left",padx=5)
    ttk.Button(action,text="Export CSV",command=export_csv).pack(side="left",padx=5)
    show(out,"Add one or more items, then calculate totals or export CSV.")
    root.mainloop()
    return 0
