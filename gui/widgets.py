from tkinter import ttk


def table(parent, columns, height=9):
    container = ttk.Frame(parent)
    tree = ttk.Treeview(container, columns=tuple(columns), show="headings", height=height)
    for key, (title, width, anchor, stretch) in columns.items():
        tree.heading(key, text=title, anchor=anchor)
        tree.column(key, width=width, minwidth=50, anchor=anchor, stretch=stretch)
    scroll = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
    horizontal = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=scroll.set, xscrollcommand=horizontal.set)
    tree.grid(row=0, column=0, sticky="nsew")
    scroll.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    container.columnconfigure(0, weight=1)
    container.rowconfigure(0, weight=1)
    return container, tree
