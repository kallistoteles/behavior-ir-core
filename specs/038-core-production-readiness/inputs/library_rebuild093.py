"""Resolve actual compiler dependencies and rebuild every affected consumer."""
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


def resolve_dependencies(raw, library_root, modules, external_roots):
    local = Path(library_root)
    external = [Path(root) for root in external_roots]
    names = {path: name for name, path in modules.items()}
    if len(names) != len(modules):
        raise ValueError('AmbiguousLibraryModule')
    dependencies = set()
    for line in raw.decode('utf-8').splitlines():
        if not line:
            continue
        path = Path(line)
        if not path.is_absolute() or '..' in path.parts or path.suffix != '.olean':
            raise ValueError('InvalidCompilerDependency')
        if path.is_relative_to(local):
            relative = path.relative_to(local).as_posix()
            if relative not in names:
                raise ValueError('UnknownLocalDependency:' + relative)
            dependencies.add(names[relative])
        elif not any(path.is_relative_to(root) for root in external):
            raise ValueError('UnadmittedExternalDependency:' + str(path))
    return sorted(dependencies)


def rebuild_order(graph, changed):
    known = set(graph)
    if not set(changed) <= known or any(not set(deps) <= known for deps in graph.values()):
        raise ValueError('UnknownDependencyNode')
    sorter = TopologicalSorter({name: sorted(set(graph[name])) for name in sorted(graph)})
    try:
        sorter.prepare()
    except CycleError as error:
        raise ValueError('CyclicLibraryDependencies') from error
    affected = set(changed)
    order = []
    while sorter.is_active():
        batch = sorted(sorter.get_ready())
        for name in batch:
            if name in affected or set(graph[name]) & affected:
                affected.add(name)
                order.append(name)
        sorter.done(*batch)
    return order
