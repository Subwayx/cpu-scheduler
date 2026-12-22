"""Run with Python 3 and Tkinter on macOS or Windows."""
import tkinter as tk
from tkinter import ttk
from scheduler import CASES, ALGORITHMS, example, parse, simulate, metrics, averages, compare

BG, PANEL, ALT, LINE = '#101b2a', '#18283a', '#1d3044', '#32465b'
INK, MUTED, MINT = '#f1f6fc', '#b4c8da', '#68dfc6'
COLORS = ['#64dbc3', '#88baff', '#ffb678', '#c8a5ff', '#bbdb78', '#f795b2']
RULES = {
    'FCFS': 'First Come First Served   /   Earliest arrival runs to completion.',
    'SPN': 'Shortest Process Next   /   Shortest ready job runs to completion.',
    'SRT': 'Shortest Remaining Time   /   A shorter arrival can interrupt the current job.',
    'RR': 'Round Robin   /   Take turns for up to one quantum each.'
}


class SchedulerWindow:
    def __init__(self, root):
        root.title('CPU Scheduler  •  Operating Systems')
        root.minsize(780, 650)
        root.geometry(f'950x{min(720,root.winfo_screenheight()-85)}')
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('.', background=BG, foreground=INK, font=('Helvetica',12))
        style.configure('TButton', background=ALT, borderwidth=0, padding=(10,6))
        style.map('TButton', background=[('active',LINE)])
        style.configure('Run.TButton',background=MINT,foreground=BG,font=('Helvetica',12,'bold'))
        style.map('Run.TButton',background=[('active','#9df2db')])
        for name in ['TEntry','TCombobox']:
            style.configure(name,fieldbackground=PANEL, foreground=INK, padding=5,
                            bordercolor=LINE, lightcolor=LINE,darkcolor=LINE,arrowcolor=MINT)
            style.map(name, fieldbackground=[('readonly',PANEL),('disabled',BG)],
                      foreground=[('disabled','#8597aa'),('readonly',INK)])
        root.option_add('*TCombobox*Listbox.background',PANEL)
        root.option_add('*TCombobox*Listbox.foreground',INK)
        style.configure('Treeview',background=BG,fieldbackground=BG,borderwidth=0,rowheight=25)
        style.configure('Treeview.Heading',background=LINE,foreground=INK,
                        font=('Helvetica',11,'bold'),padding=4,relief='flat')
        style.map('Treeview.Heading',background=[('active',LINE)])
        style.map('Treeview',background=[('selected','#36546b')])
        for direction in ('Horizontal','Vertical'):
            style.configure(direction+'.TScrollbar',background=LINE,troughcolor=BG,
                            bordercolor=BG,lightcolor=LINE,darkcolor=LINE,arrowcolor=MUTED,arrowsize=10)
        style.configure('Treeview',bordercolor=BG,lightcolor=BG,darkcolor=BG)
        frame = ttk.Frame(root, padding=(20,14))
        frame.pack(fill='both', expand=True)
        top = ttk.Frame(frame)
        top.pack(fill='x',pady=(0,10))
        mark = tk.Canvas(top,width=32,height=28,bg=BG,highlightthickness=0)
        mark.pack(side='left',padx=(0,9))
        for i,height in enumerate([12,24,17]):
            mark.create_rectangle(i*10,26-height,i*10+7,26,fill=COLORS[i],outline='')
        ttk.Label(top,text='CPU Scheduler',font=('Helvetica',21,'bold')).pack(side='left')
        self.case = ttk.Combobox(top, values=list(CASES), width=26, state='readonly')
        self.case.current(0)
        self.case.pack(side='right')
        self.case.bind('<<ComboboxSelected>>', self.load)
        ttk.Label(top,text='Load example    ',foreground=MUTED).pack(side='right')

        # Share column widths between fixed headings and editable process cells.
        inputs = ttk.Frame(frame)
        inputs.pack(fill='x')
        self.headers = tk.Frame(inputs,bg=LINE)
        self.headers.grid(row=0,column=0,sticky='ew')
        inputs.columnconfigure(0,weight=1)
        for i,name in enumerate(('Process name (PID)','Arrival time','CPU burst')):
            self.headers.columnconfigure(i,weight=1,uniform='input')
            tk.Label(self.headers,text=name,bg=LINE,fg=INK,font=('Helvetica',11,'bold'),
                     pady=4).grid(row=0,column=i,sticky='ew')
        self.viewport = tk.Canvas(inputs,bg=PANEL,height=120,highlightthickness=0)
        self.viewport.grid(row=1,column=0,sticky='ew')
        bar = ttk.Scrollbar(inputs,command=self.viewport.yview)
        bar.grid(row=1,column=1,sticky='ns')
        self.viewport.configure(yscrollcommand=bar.set)
        self.grid = tk.Frame(self.viewport,bg=LINE)
        for i in range(3):
            self.grid.columnconfigure(i,weight=1,uniform='input')
        self.window = self.viewport.create_window(0,0,anchor='nw',window=self.grid)
        self.viewport.bind('<Configure>',lambda e:self.viewport.itemconfigure(self.window,width=e.width))
        self.grid.bind('<Configure>',lambda e:self.viewport.configure(scrollregion=self.viewport.bbox('all')))
        self.cells = []
        actions = ttk.Frame(frame)
        actions.pack(fill='x',pady=(10,7))
        self.method = ttk.Combobox(actions,values=ALGORITHMS,width=7,state='readonly')
        self.method.current(0)
        self.method.pack(side='left')
        self.method.bind('<<ComboboxSelected>>',self.run)
        ttk.Label(actions,text='   RR quantum  ',foreground=MUTED).pack(side='left')
        self.quantum = tk.StringVar(value='2')
        self.q = ttk.Entry(actions,width=4,textvariable=self.quantum,justify='center')
        self.q.pack(side='left',padx=(0,6))
        self.q.bind('<Return>',self.run)
        self.quantum.trace_add('write',lambda *_:self.clear())
        for label,command in [('Run Simulation',self.run),('Compare All',self.compare_all),('Reset Inputs',self.load),('+ Row',self.add_row)]:
            ttk.Button(actions,text=label,command=command,style='Run.TButton' if label=='Run Simulation' else 'TButton').pack(side='left',padx=3)
        self.note = ttk.Label(frame,foreground=MUTED,wraplength=735)
        self.note.pack(anchor='w')
        self.heading = ttk.Label(frame,font=('Helvetica',14,'bold'))
        self.heading.pack(anchor='w',pady=(12,5))
        self.chart = tk.Canvas(frame,height=79,bg=PANEL,highlightthickness=0)
        self.chart.pack(fill='x')
        scroll = ttk.Scrollbar(frame,orient='horizontal',command=self.chart.xview)
        scroll.pack(fill='x')
        self.chart.configure(xscrollcommand=scroll.set)
        self.chart.bind('<Configure>',self.draw)
        self.footer = tk.Frame(frame,bg=PANEL,height=55)
        self.footer.pack(side='bottom',fill='x',pady=(8,0))
        self.footer.pack_propagate(False)
        holder = ttk.Frame(frame)
        holder.pack(fill='both',expand=True,pady=(7,0))
        self.table = ttk.Treeview(holder,show='headings',height=5)
        for i,color in enumerate([PANEL,ALT]):
            self.table.tag_configure(str(i),background=color)
        bar = ttk.Scrollbar(holder,command=self.table.yview)
        self.table.configure(yscrollcommand=bar.set)
        bar.pack(side='right',fill='y')
        self.table.pack(fill='both',expand=True)
        self.load()

    def add_row(self, values=None):
        i = len(self.cells)
        row = []
        self.grid.rowconfigure(i,minsize=24)
        for j,value in enumerate(values or ('','','')):
            var = tk.StringVar(value=value)
            field = tk.Entry(self.grid,width=1,justify='center',textvariable=var,
                             relief='flat',bd=0,highlightthickness=1,highlightbackground=BG,
                             highlightcolor=MINT,insertbackground=INK,bg=[PANEL,ALT][i%2],
                             fg=INK if j else COLORS[i%len(COLORS)],font=('Helvetica',12,'bold' if not j else 'normal'))
            field.grid(row=i,column=j,sticky='nsew')
            field.bind('<Return>',self.run)
            field.bind('<FocusIn>',lambda e,n=i:self.reveal(n))
            field.bind('<MouseWheel>',lambda e:self.viewport.yview_scroll(-1 if e.delta>0 else 1,'units'))
            var.trace_add('write',lambda *_:self.clear())
            row.append(var)
        self.cells.append(row)
        if values is None:
            self.grid.update_idletasks()
            self.grid.grid_slaves(row=i,column=0)[0].focus_set()
            self.viewport.yview_moveto(1)

    def reveal(self,i):
        first,last = self.viewport.yview()
        n = len(self.cells)
        if i/n < first:
            self.viewport.yview_moveto(i/n)
        elif (i+1)/n > last:
            self.viewport.yview_moveto((i+1)/n-(last-first))

    def read_jobs(self):
        lines = []
        for i,row in enumerate(self.cells,1):
            parts = [v.get().strip() for v in row]
            if any(parts) and any(len(v.split())!=1 for v in parts):
                raise ValueError(f'Row {i} needs one value in each column. Clear all three cells to omit the row.')
            lines.append(' '.join(parts))
        return parse('\n'.join(lines))

    def clear(self):
        self.timeline = []
        self.comparison = []
        self.chart.delete('all')
        self.table.delete(*self.table.get_children())
        for child in self.footer.winfo_children():
            child.destroy()
        self.heading.configure(text='')
        self.note.configure(text='Choose Run Simulation to refresh the results.')

    def load(self,event=None):
        for cell in self.grid.winfo_children():
            cell.destroy()
        for i in range(len(self.cells)):
            self.grid.rowconfigure(i,minsize=0)
        self.cells.clear()
        for p in example(self.case.get()):
            self.add_row((p.pid,p.arrival,p.burst))
        self.viewport.yview_moveto(0)
        self.run()

    def means(self,values):
        for name,value in zip(('Turnaround','Waiting','Response'),values):
            group = tk.Frame(self.footer,bg=PANEL)
            group.pack(side='left',expand=True)
            tk.Label(group,text='Avg. '+name.lower(),bg=PANEL,fg=MUTED,font=('Helvetica',12)).pack(side='left')
            tk.Label(group,text=f'{value:.2f}',bg=PANEL,fg=MINT,font=('Helvetica',19,'bold')).pack(side='left',padx=7)

    def show(self, headings, rows):
        self.table.configure(columns=headings)
        for name in headings:
            self.table.heading(name, text=name)
            self.table.column(name, width=710//len(headings), anchor='center')
        for i,row in enumerate(rows):
            self.table.insert('', 'end', values=row, tags=(str(i%2),))

    def run(self, event=None):
        self.clear()
        method = self.method.get()
        self.q.configure(state='normal' if method=='RR' else 'disabled')
        try:
            jobs = self.read_jobs()
            q = self.q.get().strip()
            quantum = int(q) if method=='RR' and q.isdecimal() else None
            self.timeline = simulate(jobs, method, quantum)
        except ValueError as error:
            self.note.configure(text=str(error))
            return
        self.colors = {row[0].get().strip():COLORS[i%len(COLORS)] for i,row in enumerate(self.cells)}
        self.note.configure(text=RULES[method])
        self.heading.configure(text='Gantt chart    /    '+method+(f'    q = {quantum}' if method=='RR' else ''))
        self.draw()
        self.chart.xview_moveto(0)
        rows = metrics(jobs,self.timeline)
        self.show(('PID','Arrival','Burst','Completion','Turnaround','Waiting','Response'),rows)
        self.means(averages(rows))

    def draw(self, event=None):
        self.chart.delete('all')
        if self.comparison:
            return self.draw_comparison()
        if not self.timeline:
            return
        # Keep relative durations exact and scroll when a slice is narrow.
        scale = max((self.chart.winfo_width()-64)/self.timeline[-1][2],
                    max(max(36,8*len(pid or 'Idle')+6)/(b-a) for pid,a,b in self.timeline))
        x = 32
        for pid,a,b in self.timeline:
            right = x + (b-a)*scale
            self.chart.create_rectangle(x,8,right,48,fill=self.colors.get(pid,'#536174'),outline=BG,width=2)
            self.chart.create_text((x+right)/2,28,text=pid or 'Idle',fill=BG if pid else INK,font=('Helvetica',12,'bold'))
            self.chart.create_text(x,63,text=a,fill=INK)
            x = right
        self.chart.create_text(x,63,text=self.timeline[-1][2],fill=INK)
        self.chart.configure(scrollregion=(0,0,x+32,79))

    def compare_all(self):
        self.clear()
        try:
            jobs = self.read_jobs()
        except ValueError as error:
            self.note.configure(text=str(error))
            return
        self.note.configure(text='Same inputs for every row. Round Robin uses the three comparison quanta 2, 4 and 6.')
        self.heading.configure(text='Mean waiting time    /    Shorter bars mean less waiting')
        results = list(compare(jobs))
        self.show(('Method','Mean turnaround','Mean waiting','Mean response'),
                  [(name, *(f'{v:.2f}' for v in values)) for name,values in results])
        tk.Label(self.footer,bg=PANEL,fg=MUTED,text='Choose a method and run it to see its Gantt chart.').pack(expand=True)
        self.comparison = results
        self.draw()

    def draw_comparison(self):
        width = max(self.chart.winfo_width(),700)
        self.chart.configure(scrollregion=(0,0,width,79))
        self.chart.xview_moveto(0)
        maximum = max(v[1] for _,v in self.comparison) or 1
        for i,(name,v) in enumerate(self.comparison):
            x = (i+.5)*width/6
            self.chart.create_rectangle(x-24,55,x+24,55-31*v[1]/maximum,fill=MINT if v[1]==min(row[1] for _,row in self.comparison) else '#88baff',outline='')
            self.chart.create_text(x,14,text=f'{v[1]:.2f}',fill=INK)
            self.chart.create_text(x,66,text=name,fill=INK)


if __name__ == '__main__':
    root = tk.Tk()
    SchedulerWindow(root)
    root.mainloop()
