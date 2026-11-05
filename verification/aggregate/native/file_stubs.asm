; Native file-I/O stubs for the Sajimora C7 PE runtime (Win32 x64).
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
; rt_read_file(path):
;   copies the path until NUL, CreateFileA(GENERIC_READ), GetFileSizeEx,
;   ReadFile, returns a list [status, byte...] (status 0 ok / 1 error),
;   matching the Stage 0 host_read_file contract.
; rt_write_file(path, data):
;   copies path until NUL and every data byte, CreateFileA(GENERIC_WRITE,
;   CREATE_ALWAYS), WriteFile, returns 0 on success / 1 on error.
;
; External symbols are resolved by the PE driver at emission time:
;   arena_take / rt_buf_new / rt_buf_push -> existing runtime blob offsets
;   CreateFileA / GetFileSizeEx / ReadFile / WriteFile / CloseHandle
;                                          -> IAT slots
OPTION CASEMAP:NONE

EXTERN arena_take:PROC
EXTERN rt_buf_new:PROC
EXTERN rt_buf_push:PROC
EXTERN CreateFileA:QWORD
EXTERN GetFileSizeEx:QWORD
EXTERN ReadFile:QWORD
EXTERN WriteFile:QWORD
EXTERN CloseHandle:QWORD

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
    cmp     r10, [rsp+58h]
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

END
