; Native OS and file-I/O stubs for the Sajimora C7 PE runtime (Win32 x64).
;
; ABI: called from generated code with RCX/RDX arguments, result in RAX.
; All callee-saved registers are left untouched. The frame keeps RSP
; 16-byte aligned at every call site and reserves shadow space plus three
; stack-argument slots.
;
; List handle layout (shared with the existing runtime blob):
;   [handle+0] data pointer, [handle+8] length, [handle+16] capacity.
; List elements are 8-byte integers; byte payloads use the low byte.
;
; Procedures implemented here:
;   rt_read_file(path)              -> list [status, byte...]
;   rt_write_file(path, data)       -> 0 ok / 1 error
;   rt_get_argc()                   -> argc (Int)
;   rt_get_arg(index)               -> argument string (List of Int)
;   rt_spawn_process(path, cmdline) -> hProcess (Int, -1 on failure)
;   rt_wait_process(hProcess)       -> 0 ok / -1 error
;   rt_process_exit_code(hProcess)  -> exit code / -1 error
;   rt_close_process(hProcess)      -> 0 ok / -1 error
;
OPTION CASEMAP:NONE

EXTERN arena_take:PROC
EXTERN rt_buf_new:PROC
EXTERN rt_buf_push:PROC
EXTERN CreateFileA:QWORD
EXTERN GetFileSizeEx:QWORD
EXTERN ReadFile:QWORD
EXTERN WriteFile:QWORD
EXTERN CloseHandle:QWORD
EXTERN GetCommandLineA:QWORD
EXTERN CreateProcessA:QWORD
EXTERN WaitForSingleObject:QWORD
EXTERN GetExitCodeProcess:QWORD
EXTERN GetStdHandle:QWORD
EXTERN DeleteFileA:QWORD
EXTERN CreateDirectoryA:QWORD

GENERIC_READ    EQU 80000000h
GENERIC_WRITE   EQU 40000000h
FILE_SHARE_READ EQU 1
CREATE_ALWAYS   EQU 2
OPEN_EXISTING   EQU 3
FILE_ATTRIBUTE_NORMAL EQU 80h

.code

; ---------------------------------------------------------------------------
; rt_read_file: RCX = path list handle -> RAX = result list handle
; ---------------------------------------------------------------------------
PUBLIC rt_read_file
rt_read_file PROC
    sub     rsp, 88h
    mov     [rsp+60h], rcx              ; path list
    mov     rax, [rcx+8]                ; length
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      rf_fail
    mov     [rsp+68h], rax              ; NUL-terminated path buffer

    mov     rcx, [rsp+60h]
    mov     rdx, [rcx]                  ; data pointer
    mov     r8,  [rcx+8]                ; length
    xor     r9d, r9d
rf_copy_path:
    cmp     r9, r8
    jae     rf_path_done
    mov     r10, [rdx+r9*8]
    test    r10b, r10b
    jz      rf_path_done
    mov     [rax+r9], r10b
    inc     r9
    jmp     rf_copy_path
rf_path_done:
    mov     byte ptr [rax+r9], 0

    mov     rcx, rax
    mov     edx, GENERIC_READ
    mov     r8d, FILE_SHARE_READ
    xor     r9d, r9d
    mov     qword ptr [rsp+20h], OPEN_EXISTING
    mov     qword ptr [rsp+28h], FILE_ATTRIBUTE_NORMAL
    mov     qword ptr [rsp+30h], 0
    call    qword ptr [CreateFileA]
    cmp     rax, -1
    je      rf_fail

    mov     [rsp+60h], rax              ; file handle
    mov     rcx, rax
    lea     rdx, [rsp+70h]              ; file size
    call    qword ptr [GetFileSizeEx]
    test    eax, eax
    jz      rf_close_fail

    call    rt_buf_new
    mov     [rsp+78h], rax              ; result list
    mov     rcx, rax
    xor     edx, edx
    call    rt_buf_push                 ; status 0

    mov     rax, [rsp+70h]
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      rf_close_fail
    mov     [rsp+80h], rax              ; read buffer

    mov     rcx, [rsp+60h]
    mov     rdx, rax
    mov     r8,  [rsp+70h]
    lea     r9,  [rsp+58h]              ; bytes read
    mov     qword ptr [rsp+20h], 0
    call    qword ptr [ReadFile]
    test    eax, eax
    jz      rf_close_fail

    mov     qword ptr [rsp+50h], 0
rf_push_loop:
    mov     r10, [rsp+50h]
    cmp     r10d, dword ptr [rsp+58h]   ; ReadFile count is a DWORD
    jae     rf_ok
    mov     rax, [rsp+80h]
    movzx   edx, byte ptr [rax+r10]
    mov     rcx, [rsp+78h]
    call    rt_buf_push
    mov     [rsp+78h], rax
    mov     r10, [rsp+50h]
    inc     r10
    mov     [rsp+50h], r10
    jmp     rf_push_loop

rf_ok:
    mov     rcx, [rsp+60h]
    call    qword ptr [CloseHandle]
    mov     rax, [rsp+78h]
    add     rsp, 88h
    ret

rf_close_fail:
    mov     rcx, [rsp+60h]
    call    qword ptr [CloseHandle]
rf_fail:
    call    rt_buf_new
    mov     rcx, rax
    mov     edx, 1
    call    rt_buf_push
    add     rsp, 88h
    ret
rt_read_file ENDP

; ---------------------------------------------------------------------------
; rt_write_file: RCX = path list, RDX = data list -> RAX = 0 ok / 1 error
; ---------------------------------------------------------------------------
PUBLIC rt_write_file
rt_write_file PROC
    sub     rsp, 88h
    mov     [rsp+60h], rcx              ; path list
    mov     [rsp+68h], rdx              ; data list

    mov     rax, [rcx+8]
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      wf_fail
    mov     [rsp+70h], rax              ; path buffer

    mov     rcx, [rsp+60h]
    mov     rdx, [rcx]
    mov     r8,  [rcx+8]
    xor     r9d, r9d
wf_copy_path:
    cmp     r9, r8
    jae     wf_path_done
    mov     r10, [rdx+r9*8]
    test    r10b, r10b
    jz      wf_path_done
    mov     [rax+r9], r10b
    inc     r9
    jmp     wf_copy_path
wf_path_done:
    mov     byte ptr [rax+r9], 0

    mov     rcx, rax
    mov     edx, GENERIC_WRITE
    xor     r8d, r8d
    xor     r9d, r9d
    mov     qword ptr [rsp+20h], CREATE_ALWAYS
    mov     qword ptr [rsp+28h], FILE_ATTRIBUTE_NORMAL
    mov     qword ptr [rsp+30h], 0
    call    qword ptr [CreateFileA]
    cmp     rax, -1
    je      wf_fail

    mov     [rsp+70h], rax              ; file handle
    mov     rcx, [rsp+68h]
    mov     rax, [rcx+8]
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      wf_close_fail
    mov     [rsp+78h], rax              ; data buffer

    mov     rcx, [rsp+68h]
    mov     rdx, [rcx]
    mov     r8,  [rcx+8]
    xor     r9d, r9d
wf_copy_data:
    cmp     r9, r8
    jae     wf_data_done
    mov     r10, [rdx+r9*8]
    mov     [rax+r9], r10b
    inc     r9
    jmp     wf_copy_data
wf_data_done:
    mov     rcx, [rsp+70h]
    mov     rdx, [rsp+78h]
    mov     r8,  [rsp+68h]
    mov     r8,  [r8+8]
    lea     r9,  [rsp+58h]              ; bytes written
    mov     qword ptr [rsp+20h], 0
    call    qword ptr [WriteFile]
    test    eax, eax
    jz      wf_close_fail

    mov     rcx, [rsp+70h]
    call    qword ptr [CloseHandle]
    xor     eax, eax
    add     rsp, 88h
    ret

wf_close_fail:
    mov     rcx, [rsp+70h]
    call    qword ptr [CloseHandle]
wf_fail:
    mov     eax, 1
    add     rsp, 88h
    ret
rt_write_file ENDP

; ---------------------------------------------------------------------------
; rt_get_argc: returns RAX = argc (Int)
; ---------------------------------------------------------------------------
PUBLIC rt_get_argc
rt_get_argc PROC
    sub     rsp, 28h
    call    qword ptr [GetCommandLineA]
    test    rax, rax
    jz      argc_zero
    mov     rcx, rax                    ; rcx = ptr
    xor     eax, eax                    ; eax = count
argc_skip_ws:
    movzx   edx, byte ptr [rcx]
    test    dl, dl
    jz      argc_done
    cmp     dl, ' '
    je      argc_inc_ws
    cmp     dl, 9                       ; tab
    je      argc_inc_ws
    jmp     argc_start_token
argc_inc_ws:
    inc     rcx
    jmp     argc_skip_ws

argc_start_token:
    inc     eax                         ; token count++
    xor     r8d, r8d                    ; in_quotes = 0
argc_scan_token:
    movzx   edx, byte ptr [rcx]
    test    dl, dl
    jz      argc_done
    cmp     dl, '"'
    jne     argc_check_ws
    xor     r8d, 1                      ; toggle in_quotes
    inc     rcx
    jmp     argc_scan_token
argc_check_ws:
    test    r8d, r8d
    jnz     argc_inc_char
    cmp     dl, ' '
    je      argc_token_done
    cmp     dl, 9
    je      argc_token_done
argc_inc_char:
    inc     rcx
    jmp     argc_scan_token
argc_token_done:
    inc     rcx
    jmp     argc_skip_ws

argc_zero:
    xor     eax, eax
argc_done:
    add     rsp, 28h
    ret
rt_get_argc ENDP

; ---------------------------------------------------------------------------
; rt_get_arg: RCX = index (Int) -> RAX = List of Int (argument string)
; ---------------------------------------------------------------------------
PUBLIC rt_get_arg
rt_get_arg PROC
    sub     rsp, 48h
    mov     [rsp+30h], rcx              ; target index
    test    rcx, rcx
    js      arg_empty                   ; negative index -> empty list

    call    qword ptr [GetCommandLineA]
    test    rax, rax
    jz      arg_empty
    mov     rcx, rax                    ; rcx = ptr
    xor     r9,  r9                     ; cur_index = 0

arg_skip_ws:
    movzx   edx, byte ptr [rcx]
    test    dl, dl
    jz      arg_empty
    cmp     dl, ' '
    je      arg_inc_ws
    cmp     dl, 9
    je      arg_inc_ws
    jmp     arg_check_match
arg_inc_ws:
    inc     rcx
    jmp     arg_skip_ws

arg_check_match:
    cmp     r9, [rsp+30h]
    je      arg_found_token
    ; skip current token
    xor     r8d, r8d                    ; in_quotes = 0
arg_skip_token:
    movzx   edx, byte ptr [rcx]
    test    dl, dl
    jz      arg_empty
    cmp     dl, '"'
    jne     arg_skip_chk_ws
    xor     r8d, 1
    inc     rcx
    jmp     arg_skip_token
arg_skip_chk_ws:
    test    r8d, r8d
    jnz     arg_skip_inc_char
    cmp     dl, ' '
    je      arg_skip_token_done
    cmp     dl, 9
    je      arg_skip_token_done
arg_skip_inc_char:
    inc     rcx
    jmp     arg_skip_token
arg_skip_token_done:
    inc     rcx
    inc     r9
    jmp     arg_skip_ws

arg_found_token:
    mov     [rsp+38h], rcx              ; save ptr
    call    rt_buf_new
    mov     [rsp+40h], rax              ; result list
    mov     rcx, [rsp+38h]
    xor     r8d, r8d                    ; in_quotes = 0

arg_emit_loop:
    movzx   edx, byte ptr [rcx]
    test    dl, dl
    jz      arg_done
    cmp     dl, '"'
    jne     arg_emit_chk_ws
    xor     r8d, 1                      ; toggle quotes without emitting
    inc     rcx
    jmp     arg_emit_loop
arg_emit_chk_ws:
    test    r8d, r8d
    jnz     arg_emit_char
    cmp     dl, ' '
    je      arg_done
    cmp     dl, 9
    je      arg_done
arg_emit_char:
    mov     [rsp+38h], rcx
    mov     [rsp+28h], r8
    mov     rcx, [rsp+40h]
    ; rdx already has byte
    call    rt_buf_push
    mov     [rsp+40h], rax
    mov     rcx, [rsp+38h]
    mov     r8,  [rsp+28h]
    inc     rcx
    jmp     arg_emit_loop

arg_empty:
    call    rt_buf_new
    add     rsp, 48h
    ret

arg_done:
    mov     rax, [rsp+40h]
    add     rsp, 48h
    ret
rt_get_arg ENDP

; ---------------------------------------------------------------------------
; rt_spawn_process: RCX = path list, RDX = cmdline list -> RAX = hProcess (Int)
; ---------------------------------------------------------------------------
PUBLIC rt_spawn_process
rt_spawn_process PROC
    sub     rsp, 0F8h
    mov     [rsp+0E0h], rcx             ; path list
    mov     [rsp+0E8h], rdx             ; cmdline list

    ; If path list length > 0, copy to arena; else NULL
    xor     rax, rax
    mov     [rsp+0D0h], rax             ; path ptr = NULL
    test    rcx, rcx
    jz      sp_prepare_cmd
    mov     rax, [rcx+8]                ; path length
    test    rax, rax
    jz      sp_prepare_cmd
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      sp_fail
    mov     [rsp+0D0h], rax             ; path buffer ptr
    mov     rcx, [rsp+0E0h]
    mov     rdx, [rcx]                  ; data ptr
    mov     r8,  [rcx+8]                ; length
    xor     r9d, r9d
sp_copy_path:
    cmp     r9, r8
    jae     sp_path_done
    mov     r10, [rdx+r9*8]
    test    r10b, r10b
    jz      sp_path_done
    mov     [rax+r9], r10b
    inc     r9
    jmp     sp_copy_path
sp_path_done:
    mov     byte ptr [rax+r9], 0

sp_prepare_cmd:
    ; Copy cmdline list to arena
    mov     rcx, [rsp+0E8h]
    test    rcx, rcx
    jz      sp_fail
    mov     rax, [rcx+8]                ; cmdline length
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      sp_fail
    mov     [rsp+0D8h], rax             ; cmdline buffer ptr
    mov     rcx, [rsp+0E8h]
    mov     rdx, [rcx]
    mov     r8,  [rcx+8]
    xor     r9d, r9d
sp_copy_cmd:
    cmp     r9, r8
    jae     sp_cmd_done
    mov     r10, [rdx+r9*8]
    mov     [rax+r9], r10b
    inc     r9
    jmp     sp_copy_cmd
sp_cmd_done:
    mov     byte ptr [rax+r9], 0

    ; Zero STARTUPINFOA (104 bytes at rsp+50h)
    lea     rdi, [rsp+50h]
    xor     eax, eax
    mov     ecx, 13                     ; 13 * 8 = 104 bytes
sp_zero_si:
    mov     qword ptr [rdi], 0
    add     rdi, 8
    dec     ecx
    jnz     sp_zero_si
    mov     dword ptr [rsp+50h], 68h    ; cb = 104 (sizeof STARTUPINFOA)

    ; Zero PROCESS_INFORMATION (24 bytes at rsp+0B8h)
    mov     qword ptr [rsp+0B8h], 0
    mov     qword ptr [rsp+0C0h], 0
    mov     qword ptr [rsp+0C8h], 0

    ; Call CreateProcessA
    mov     rcx, [rsp+0D0h]             ; lpApplicationName
    mov     rdx, [rsp+0D8h]             ; lpCommandLine
    xor     r8d, r8d                    ; lpProcessAttributes = NULL
    xor     r9d, r9d                    ; lpThreadAttributes = NULL
    mov     qword ptr [rsp+20h], 0      ; bInheritHandles = FALSE
    mov     qword ptr [rsp+28h], 0      ; dwCreationFlags = 0
    mov     qword ptr [rsp+30h], 0      ; lpEnvironment = NULL
    mov     qword ptr [rsp+38h], 0      ; lpCurrentDirectory = NULL
    lea     rax, [rsp+50h]
    mov     [rsp+40h], rax              ; lpStartupInfo
    lea     rax, [rsp+0B8h]
    mov     [rsp+48h], rax              ; lpProcessInformation
    call    qword ptr [CreateProcessA]
    test    eax, eax
    jz      sp_fail

    ; Close thread handle immediately to prevent leak
    mov     rcx, [rsp+0C0h]             ; pi.hThread
    test    rcx, rcx
    jz      sp_ret_proc
    call    qword ptr [CloseHandle]

sp_ret_proc:
    mov     rax, [rsp+0B8h]             ; pi.hProcess
    add     rsp, 0F8h
    ret

sp_fail:
    mov     rax, -1
    add     rsp, 0F8h
    ret
rt_spawn_process ENDP

; ---------------------------------------------------------------------------
; rt_wait_process: RCX = hProcess -> RAX = 0 ok / -1 error
; ---------------------------------------------------------------------------
PUBLIC rt_wait_process
rt_wait_process PROC
    sub     rsp, 28h
    test    rcx, rcx
    jle     wp_fail
    mov     rdx, 0FFFFFFFFh             ; INFINITE
    call    qword ptr [WaitForSingleObject]
    test    eax, eax                    ; WAIT_OBJECT_0 = 0
    jnz     wp_fail
    xor     eax, eax
    add     rsp, 28h
    ret
wp_fail:
    mov     rax, -1
    add     rsp, 28h
    ret
rt_wait_process ENDP

; ---------------------------------------------------------------------------
; rt_process_exit_code: RCX = hProcess -> RAX = exit code / -1 error
; ---------------------------------------------------------------------------
PUBLIC rt_process_exit_code
rt_process_exit_code PROC
    sub     rsp, 38h
    test    rcx, rcx
    jle     pec_fail
    mov     [rsp+28h], rcx
    lea     rdx, [rsp+20h]              ; &exitCode
    call    qword ptr [GetExitCodeProcess]
    test    eax, eax
    jz      pec_fail
    mov     eax, dword ptr [rsp+20h]
    add     rsp, 38h
    ret
pec_fail:
    mov     rax, -1
    add     rsp, 38h
    ret
rt_process_exit_code ENDP

; ---------------------------------------------------------------------------
; rt_close_process: RCX = hProcess -> RAX = 0 ok / -1 error
; ---------------------------------------------------------------------------
PUBLIC rt_close_process
rt_close_process PROC
    sub     rsp, 28h
    test    rcx, rcx
    jle     cp_fail
    call    qword ptr [CloseHandle]
    test    eax, eax
    jz      cp_fail
    xor     eax, eax
    add     rsp, 28h
    ret
cp_fail:
    mov     rax, -1
    add     rsp, 28h
    ret
rt_close_process ENDP

; ---------------------------------------------------------------------------
; rt_print: RCX = string list -> RAX = 0 ok / 1 error
; ---------------------------------------------------------------------------
PUBLIC rt_print
rt_print PROC
    sub     rsp, 48h
    mov     [rsp+30h], rcx
    test    rcx, rcx
    jz      pr_ret
    mov     rax, [rcx+8]
    test    rax, rax
    jz      pr_ret
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      pr_ret
    mov     [rsp+38h], rax

    mov     rcx, [rsp+30h]
    mov     rdx, [rcx]
    mov     r8,  [rcx+8]
    xor     r9d, r9d
pr_copy:
    cmp     r9, r8
    jae     pr_copied
    mov     r10, [rdx+r9*8]
    mov     [rax+r9], r10b
    inc     r9
    jmp     pr_copy
pr_copied:
    mov     byte ptr [rax+r9], 0

    mov     ecx, -11
    call    qword ptr [GetStdHandle]
    cmp     rax, -1
    je      pr_ret
    test    rax, rax
    jz      pr_ret
    mov     rcx, rax
    mov     rdx, [rsp+38h]
    mov     r8,  [rsp+30h]
    mov     r8,  [r8+8]
    lea     r9,  [rsp+28h]
    mov     qword ptr [rsp+20h], 0
    call    qword ptr [WriteFile]

pr_ret:
    xor     eax, eax
    add     rsp, 48h
    ret
rt_print ENDP

; ---------------------------------------------------------------------------
; rt_delete_file: RCX = path list -> RAX = 0 ok / 1 error
; ---------------------------------------------------------------------------
PUBLIC rt_delete_file
rt_delete_file PROC
    sub     rsp, 38h
    mov     [rsp+28h], rcx
    test    rcx, rcx
    jz      df_fail
    mov     rax, [rcx+8]
    test    rax, rax
    jz      df_fail
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      df_fail
    mov     [rsp+20h], rax
    mov     rcx, [rsp+28h]
    mov     rdx, [rcx]
    mov     r8,  [rcx+8]
    xor     r9d, r9d
df_copy:
    cmp     r9, r8
    jae     df_copied
    mov     r10, [rdx+r9*8]
    test    r10b, r10b
    jz      df_copied
    mov     [rax+r9], r10b
    inc     r9
    jmp     df_copy
df_copied:
    mov     byte ptr [rax+r9], 0
    mov     rcx, rax
    call    qword ptr [DeleteFileA]
    test    eax, eax
    jz      df_fail
    xor     eax, eax
    add     rsp, 38h
    ret
df_fail:
    mov     eax, 1
    add     rsp, 38h
    ret
rt_delete_file ENDP

; ---------------------------------------------------------------------------
; rt_create_dir: RCX = path list -> RAX = 0 ok / 1 error
; ---------------------------------------------------------------------------
PUBLIC rt_create_dir
rt_create_dir PROC
    sub     rsp, 38h
    mov     [rsp+28h], rcx
    test    rcx, rcx
    jz      cd_fail
    mov     rax, [rcx+8]
    test    rax, rax
    jz      cd_fail
    add     rax, 16
    mov     rcx, rax
    call    arena_take
    test    rax, rax
    jz      cd_fail
    mov     [rsp+20h], rax
    mov     rcx, [rsp+28h]
    mov     rdx, [rcx]
    mov     r8,  [rcx+8]
    xor     r9d, r9d
cd_copy:
    cmp     r9, r8
    jae     cd_copied
    mov     r10, [rdx+r9*8]
    test    r10b, r10b
    jz      cd_copied
    mov     [rax+r9], r10b
    inc     r9
    jmp     cd_copy
cd_copied:
    mov     byte ptr [rax+r9], 0
    mov     rcx, rax
    xor     edx, edx
    call    qword ptr [CreateDirectoryA]
    xor     eax, eax
    add     rsp, 38h
    ret
cd_fail:
    mov     eax, 1
    add     rsp, 38h
    ret
rt_create_dir ENDP

END
