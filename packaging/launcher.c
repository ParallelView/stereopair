// Runs desktop.py inside the app's own process, so that macOS shows the app's name and icon.
#include <dlfcn.h>
#include <limits.h>
#include <mach-o/dyld.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    char raw[PATH_MAX], self[PATH_MAX], resources[PATH_MAX], library[PATH_MAX], script[PATH_MAX];
    uint32_t size = sizeof raw;
    if (_NSGetExecutablePath(raw, &size) || !realpath(raw, self)) return 1;
    snprintf(resources, sizeof resources, "%s", self);
    *strrchr(resources, '/') = 0;
    snprintf(strrchr(resources, '/'), 11, "/Resources");
    snprintf(library, sizeof library, "%s/python/lib/libpython3.13.dylib", resources);
    snprintf(script, sizeof script, "%s/app/desktop.py", resources);
    strcat(resources, "/python");
    setenv("PYTHONHOME", resources, 1);
    setenv("PYTHONNOUSERSITE", "1", 1);
    setenv("PYTHONDONTWRITEBYTECODE", "1", 1);  // Writing inside the app would break its signature.
    unsetenv("PYTHONPATH");
    void *python = dlopen(library, RTLD_NOW | RTLD_GLOBAL);
    int (*run)(int, char **) = python ? (int (*)(int, char **))dlsym(python, "Py_BytesMain") : NULL;
    if (!run) {
        fprintf(stderr, "%s\n", dlerror());
        return 1;
    }
    char **arguments = calloc(argc + 2, sizeof *arguments);
    arguments[0] = self;
    arguments[1] = script;
    for (int i = 1; i < argc; i++) arguments[i + 1] = argv[i];
    return run(argc + 1, arguments);
}
