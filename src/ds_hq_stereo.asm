INCLUDE "src\\hardware.inc"

SECTION "Timer interrupt", ROM0[$50]
TimerInterrupt:
    ld a, [hli]
	ld d, a
	or e
	ldh [rNR12], a
	swap d
	ld a, d
	or e
	ldh [rNR22], a
	ld a, [hli]
	ld d, a
	ld a, $80
	ldh [rNR24], a
	ldh [rNR14], a
	ld a, d
	ldh [rNR50], a     

	bit 7, h
	jr z, endSample
	ld h, $30
	inc bc
	ld [hl], b
	dec h
	ld [hl], c
	ld h, $40

	; ==========================================
	; 新增：检测是否播放到最后一个 Bank 并延时重播
	; ==========================================
	ld a, b
	cp HIGH(AUDIO_END_BANK)
	jr nz, endSample
	ld a, c
	cp LOW(AUDIO_END_BANK)
	jr nz, endSample
	
	; ------------------------------------------
	; 【完美静音修复：关闭主音量，保护 DAC 不受损】
	; ------------------------------------------
	ldh a, [rNR50]
	ld [$C001], a       ; 将当前的主音量备份到内存 $C001
	ldh a, [rNR51]
	ld [$C002], a       ; 将当前的声道分配备份到内存 $C002
	
	xor a
	ldh [rNR50], a      ; 彻底关闭主混合器（静音）
	ldh [rNR51], a      ; 断开左右声道输出
	; ------------------------------------------

	; 开始 1 秒延时 (★注意：ds_双速文件 d 设为 6，ss_单速文件 d 设为 3)
	ld d, 6             
.delayOuter:
	ld bc, 50000        
.delayInner:
	dec bc              
	ld a, b             
	or c                
	jr nz, .delayInner  
	dec d
	jr nz, .delayOuter

	jp RestartAudio
	; ==========================================

endSample:
	reti
waitSample:
	jr waitSample

SECTION "Header", ROM0[$100]

EntryPoint:
	di
	jp Start

REPT $150 - $104
	db 0
ENDR

SECTION "Game code", ROM0[$150]

Start:
    ld a, b
    ld [$C000], a       
	di	
	INCLUDE "src\\display_gbc.asm"
	ld a, $01
	ldh [rKEY1], a
	stop
	nop
RestartAudio:
	di
	ld sp, $fffe
	xor a
	ldh [rTAC], a       ; 停止定时器，防止重初始化期间再次触发
	ldh [rIE], a
	ldh [rIF], a        ; 清除 1 秒静音期间积累的挂起 Timer 中断
	ld [$3000], a       ; 显式切回 MBC5 Bank 1（避免首帧留在尾页）
	inc a
	ld [$2000], a
	xor a
	ldh [rNR52], a
	cpl
	ldh [rNR52], a

	ld hl, $4000
	ld bc, $0001
	ld sp, $fffe

	ld a, $e0
	ldh [rNR13], a
	ldh [rNR23], a

	ld a, $c0
	ldh [rNR11], a
	ldh [rNR21], a

	ld a, $0f
	ldh [rNR12], a
	ldh [rNR22], a

	ld a, $87
	ldh [rDIV], a
	ldh [rNR14], a

stallPulse1:
	ldh a, [rDIV]
	cp 19
	jr nz, stallPulse1

	xor a
	ldh [rNR13], a

	ld a, $80
	ldh [rNR14], a

	ld a, $87
	ldh [rDIV], a
	ldh [rNR24], a

stallPulse2:
	ldh a, [rDIV]
	cp 19
	jr nz, stallPulse2

	xor a
	ldh [rNR23], a

	ld a, $80
	ldh [rNR24], a
	ldh [rNR14], a

	ld e, $0f

	ld a, $12
	ldh [rNR51], a
	ld a, $77
	ldh [rNR50], a