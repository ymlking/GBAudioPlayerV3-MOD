INCLUDE "src\\hardware.inc"

SECTION "Timer interrupt", ROM0[$50]
TimerInterrupt:
playSample:
	bit 7, h 			;2
	jr z, contSample 	;2/3
	ld hl, $4001 		;3
	inc bc 				;2

	; ==========================================
	; 新增：检测是否播放到最后一个 Bank 并延时重播
	; ==========================================
	ld a, b
	cp HIGH(AUDIO_END_BANK)
	jr nz, contSample
	ld a, c
	cp LOW(AUDIO_END_BANK)
	jr nz, contSample

	; ------------------------------------------
	; 【完美静音：直接写死 0 关闭声音】
	; ------------------------------------------
	xor a
	ldh [rNR50], a      ; 彻底关闭主混合器（静音）
	ldh [rNR51], a      ; 断开左右声道输出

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

contSample:
	push bc 			;4

	ld a, [hli]			;2
	ld d, a 			;1
	or $0f				;2
	ldh [rNR12], a 		;3
	swap d 				;2
	ld a, d 			;1
	or $0f 				;2
	ldh [rNR22], a 		;3

	ld sp, $ff26 		;3
	ld a, [hli] 		;2
	ld e, a 			;1
	ld a, [hli] 		;2
	ld d, a 			;1
	ld a, $80 			;2
	ldh [rNR24], a 		;3
	ldh [rNR14], a 		;3
	push de 			;4
	ld sp, $3003 		;3
	ei 					;1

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

	xor a
	ldh [rNR30], a

	ld c, $30
	ld b, 16
	ld a, $ff
writeWave:
	ldh [c], a
	inc c
	dec b
	jr nz, writeWave

	ld a, $ff
	ldh [rNR33], a
	ld a, $0f
	ldh [rNR42], a

	ld a, $80
	ldh [rNR30], a
	ld a, $20
	ldh [rNR32], a
	ld a, $87
	ldh [rNR34], a

	ld hl, $4001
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