#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR args, int show) {
    wchar_t folder[32768], python[32768], command[32768];
    const DWORD length = GetModuleFileNameW(NULL, folder, 32768);
    if (!length || length >= 32768) goto error;
    wchar_t *slash = wcsrchr(folder, L'\\');
    if (!slash) goto error;
    *slash = L'\0';
    if (swprintf(python, 32768, L"%ls\\runtime\\pythonw.exe", folder) < 0 ||
        swprintf(command, 32768, L"\"%ls\" -B -m desktop", python) < 0) goto error;
    STARTUPINFOW startup = { sizeof(startup) };
    PROCESS_INFORMATION child = {0};
    if (!CreateProcessW(python, command, NULL, NULL, FALSE, 0, NULL, folder, &startup, &child))
        goto error;
    CloseHandle(child.hThread);
    CloseHandle(child.hProcess);
    return 0;

error:
    MessageBoxW(NULL, L"Extract the entire ZIP to a folder, then open DiplomaGenerator.exe again.",
                L"Diploma Generator could not start", MB_OK | MB_ICONERROR);
    return 1;
}
