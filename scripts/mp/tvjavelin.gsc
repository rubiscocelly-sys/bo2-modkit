/*
	tvjavelin.gsc - Prototype: MW3 Javelin (javelinmw3_mp) -> TV-guided missile.

	Purpose:
	  Turns the MW3-ported Javelin (javelinmw3_mp, stock direct-fire rocket with
	  guidedMissileType=None) into a player-steered TV-guided missile using
	  Hellstorm's remote_missile_missile_mp (guidedMissileType=Hellfire) and
	  linktomissile(rocket, 1). Bots keep stock direct-fire behavior.

	Install: storage\t6\scripts\mp\tvjavelin.gsc (installed 2026-11-29; also
	shipped by the MW3 lite one-click installer). Plutonium T6 loads
	scripts\mp\*.gsc on every map; init() returns at once unless fs_game
	contains one of scr_tvjavelin_mods (default: mp_mw3_launchers
	mp_mw3_weapons_lite mp_weaponforge), so other mods are untouched.
	Final user-tested setup (v8, 2026-11-29): mode 2, move 1, smooth 0.4,
	warhead camera, xm25 overlay 1023-wide + black bars.

	Modes (scr_tvjavelin):
	  0 = off (stock direct-fire javelin)
	  1 = Hellfire link: delete the rocket, magicbullet remote_missile_missile_mp,
	      linktomissile. Engine steers from the view but clamps pitch like the
	      Hellstorm (cannot level out from a ground launch) - kept for comparison.
	  2 = script-steered (default): delete the rocket, fly a script_model with
	      the javelin rocket model, view through cameraactivate (stock builtin,
	      used by mp_nuketown_2020 end camera). Each 0.05 s the flight direction
	      turns toward the player's view direction, limited by
	      scr_tvjavelin_turnrate. On impact / timeout / early detonate a real
	      javelinmw3_mp rocket is magicbullet'ed point blank, so damage, fx,
	      sound and kill credit are the javelin's own.

	Dvars:
	  scr_tvjavelin          (int,   default 2)    mode, see above
	  scr_tvjavelin_speed    (float, default 600) mode 2 flight speed (units/s)
	  scr_tvjavelin_model    (str, default projectile_sidewinder_missile = Lodestar missile)
	                         flying model; projectile_sa6_missile_desert_mp = Hellstorm,
	                         t6_wpn_launch_smaw_missile = old SMAW rocket
	  scr_tvjavelin_turnrate (float, default 140)  mode 2 max turn (degrees/s)
	  scr_tvjavelin_hold     (int,   default 2)    mode 2 body hold: 0 none, 1 freezecontrols
	                                               (v2: mouse did NOT steer), 2 playerlinktodelta
	                                               to an anchor (createfx style, look stays free)
	  scr_tvjavelin_input    (int,   default 1)    mode 2 steering: 0 view + move keys,
	                                               1 view delta only, 2 move keys only
	  scr_tvjavelin_keyrate  (float, default 1.0)  move-key steering = keyrate * turnrate
	  scr_tvjavelin_invert   (int,   default 0)    1 = invert pitch
	  scr_tvjavelin_camback  (float, default 60)   camera distance behind the rocket
	  scr_tvjavelin_cam      (int,   default 1)    0 = no camera (diagnosis: stay first person)
	  scr_tvjavelin_smooth   (float, default 0.4)  target low-pass, 1 = off, smaller = smoother/laggier
	  scr_tvjavelin_move     (int,   default 1)    0 = moveto/rotateto per tick (shakes, v6 test),
	                                               1 = set origin/angles directly (smooth, v6 test)
	  scr_tvjavelin_camview  (int,   default 1)    1 = camera at the warhead (own rocket hidden),
	                                               0 = chase camera scr_tvjavelin_camback behind
	  scr_tvjavelin_camfwd   (float, default 12)   nose camera offset ahead of the rocket origin
	  scr_tvjavelin_overlay  (str,   default "scope_overlay_xm25mw3")  fullscreen overlay material
	                                               ("none" = off); needs a mod that has the XM25 port
	  scr_tvjavelin_ovl_aspect (float, 1.7778)     screen width / height (16:9); script cannot read it
	  scr_tvjavelin_ovl_ratio  (float, 4.0)        overlay image width / height (xm25: 3840x960)
	  scr_tvjavelin_ovl_bars   (int,   1)          black bars above / below the overlay
	  (hud width/height are 10-bit network fields, max 1023 - see tvj_overlay_create)
	  scr_tvjavelin_missile  (str,   default "remote_missile_missile_mp")
	  scr_tvjavelin_hud      (int,   default 2)    0 = off, 1 = clientflag(2) + stock HUD (risky, see 3),
	                                               2 = clientflag(2) only
	  scr_tvjavelin_vision   (int,   default 1)    1 = use level.remote_missile_vision if defined
	  scr_tvjavelin_detonate (int,   default 1)    1 = press attack after release to detonate early
	  scr_tvjavelin_timeout  (float, default 12.0) max flight seconds before auto-detonate/cleanup
	  scr_tvjavelin_debug    (int,   default 0)    1 = print spawn/end debug lines to player

	Mode 2 in-game test 2026-11-29 (v2): camera switched and was smooth with a
	slight vertical bob, NO steering at all (freezecontrols + absolute view),
	second fire only ended guidance (no blast), view returned fine.
	v3 changes: hold via playerlinktodelta, steering from per-tick view
	delta (view re-centred each tick) + move keys, camera moved directly (not
	linked), blast = magicbullet + detonate.
	v3 test: no input at all -> rocket climbs at once, bobs up/down, view rolls
	clockwise each bob; iprintln debug not visible under the camera. Cause:
	setplayerangles re-centre fed back into the per-tick delta.
	v4: no setplayerangles; target = launch angles + (view now - view at
	launch) + accumulated move-key offset, rate limited. Diagnostics go to
	console.log via println ("[script]: tvj4: ..."), scr_tvjavelin_debug now
	defaults to 1.
	v4 test: server froze ("potential infinite loop in script" right after
	the launch log, no tick log) then the game crashed. Cause: the while-loop
	angle wrap got a huge/Inf value (move-key offset accumulated unclamped,
	getnormalizedmovement() suspected of returning garbage while linked).
	v5: loop-free floor() wrap, every input passed through tvj_finite/clamp,
	raw inputs logged before any math, default input = view only (1).
	v5 test: mouse steering WORKS (hold 2 + camera, and also with cam 0).
	Camera shake grows with how much you steer. WASD does nothing:
	getnormalizedmovement() appears unusable while linked (the log line with
	mv never printed) -> move keys are not supported under hold 2. Early
	detonate not tried yet.
	v6: turn speed low-pass (scr_tvjavelin_smooth), A/B direct-set movement
	(scr_tvjavelin_move 1).
	v6 test: move 0 still shakes, keeps shaking after hard turns and decays
	slowly; move 1 basically fine. Mid-air detonate works.
	v7: move 1 default, target low-pass instead of turn-speed low-pass,
	camera at the warhead (rocket hidden from the owner), XM25 scope overlay
	as a client hud elem. v7 untested (overlay may not draw under
	cameraactivate - iprintln did not).
	v7 test: smooth, no shake. Overlay draws but squeezed left-right: hud
	width 1920 wrapped to 896 (10-bit field). v8: aspect-correct overlay
	(fullscreen alignment, width 1023, height from aspect) + black bars.
	v8 test: OK, user accepted. v9 = v8 + fs_game gate only.

	Untested assumptions (offline static draft only - NOT tested in-game yet):
	  1. Hellstorm missile flight feel when fired horizontally from ground level:
	     remote_missile_missile_mp has projectileSpeed=10 and projIgnitionDelay=500ms
	     before accelerating (designed for top-down sky launch at z=18000). Ground-level
	     horizontal launch may sag, stall, or hit nearby geometry before ignition.
	     Use scr_tvjavelin_missile to swap to a custom missile weapon asset later.
	  2. Muzzle clearance (self geteye() + forward * 60): if the player fires within
	     60 units of a wall or cover, startpos may spawn inside/behind geometry.
	  3. Stock create_missile_hud() starts targeting_hud_think() -> getvalidtargets(),
	     which divides by forward[2] (_remotemissile.gsc:519). Firing dead-flat
	     (forward[2] == 0) may trigger a script divide-by-zero error in that thread;
	     reticle_hud_think() also computes rocket.origin[2] - self.origin[2] clamped
	     at 0.1. Set scr_tvjavelin_hud 2 (clientflag only) or 0 if issues occur.
	  4. setclientflag(2) client-side CSC behavior when not initiated through stock
	     _remotemissile::_fire() / initridekillstreak() is unverified.
	  5. missile_sound_play() uses Hellstorm loop aliases (wpn_remote_missile_loop_plr/npc);
	     whether those sound aliases are loaded on all maps without Hellstorm equipped
	     is unverified.
	  6. attackbuttonpressed() early-detonate while linked via linktomissile(rocket, 1)
	     is unverified (whether engine consumes attack input or passes it to GSC).
	  7. Whether clearusingremote() + javelinmw3_mp reload/switch animation interacts
	     cleanly when unlinking after firing the last rocket is unverified.
*/

init()
{
	/* only act when a mod that carries javelinmw3_mp + the xm25 overlay is
	   loaded; with any other mod (or none) do nothing, precache nothing */
	if ( !tvj_mod_supported() )
	{
		return;
	}

	precacheitem( "remote_missile_missile_mp" );

	tvj_init_dvar_int( "scr_tvjavelin", 2 );
	tvj_init_dvar_float( "scr_tvjavelin_speed", 600.0 );
	tvj_init_dvar_float( "scr_tvjavelin_turnrate", 140.0 );
	tvj_init_dvar_int( "scr_tvjavelin_hold", 2 );
	tvj_init_dvar_int( "scr_tvjavelin_input", 1 );
	tvj_init_dvar_float( "scr_tvjavelin_keyrate", 1.0 );
	tvj_init_dvar_int( "scr_tvjavelin_invert", 0 );
	tvj_init_dvar_float( "scr_tvjavelin_camback", 60.0 );
	tvj_init_dvar_float( "scr_tvjavelin_smooth", 0.4 );
	tvj_init_dvar_int( "scr_tvjavelin_move", 1 );
	tvj_init_dvar_int( "scr_tvjavelin_camview", 1 );
	tvj_init_dvar_float( "scr_tvjavelin_camfwd", 12.0 );
	tvj_init_dvar_str( "scr_tvjavelin_overlay", "scope_overlay_xm25mw3" );
	tvj_init_dvar_float( "scr_tvjavelin_ovl_aspect", 1.7778 );
	tvj_init_dvar_float( "scr_tvjavelin_ovl_ratio", 4.0 );
	tvj_init_dvar_int( "scr_tvjavelin_ovl_bars", 1 );
	precacheshader( "white" );

	/* "" means unset (default restored above); "none" turns the overlay off */
	if ( getdvar( "scr_tvjavelin_overlay" ) != "" && getdvar( "scr_tvjavelin_overlay" ) != "none" )
	{
		precacheshader( getdvar( "scr_tvjavelin_overlay" ) );
	}
	tvj_init_dvar_str( "scr_tvjavelin_model", "projectile_sidewinder_missile" );
	precachemodel( "t6_wpn_launch_smaw_missile" );
	precachemodel( "projectile_sa6_missile_desert_mp" );
	precachemodel( "projectile_sidewinder_missile" );
	if ( getdvar( "scr_tvjavelin_model" ) != "" )
	{
		precachemodel( getdvar( "scr_tvjavelin_model" ) );
	}
	precachemodel( "tag_origin" );
	tvj_init_dvar_float( "scr_tvjavelin_trailback", 60.0 );
	tvj_init_dvar_str( "scr_tvjavelin_trail", "weapon/remote_mortar/fx_rmt_mortar_trail" );
	level.tvj_trail_fx = undefined;
	if ( getdvar( "scr_tvjavelin_trail" ) != "" && getdvar( "scr_tvjavelin_trail" ) != "none" )
	{
		level.tvj_trail_fx = loadfx( getdvar( "scr_tvjavelin_trail" ) );
	}
	tvj_init_dvar_str( "scr_tvjavelin_missile", "remote_missile_missile_mp" );
	tvj_init_dvar_int( "scr_tvjavelin_hud", 2 );
	tvj_init_dvar_int( "scr_tvjavelin_vision", 1 );
	tvj_init_dvar_int( "scr_tvjavelin_detonate", 1 );
	tvj_init_dvar_float( "scr_tvjavelin_timeout", 12.0 );
	tvj_init_dvar_int( "scr_tvjavelin_debug", 0 );
	tvj_init_dvar_int( "scr_tvjavelin_cam", 1 );

	missile_weap = getdvar( "scr_tvjavelin_missile" );

	if ( missile_weap != "" && missile_weap != "remote_missile_missile_mp" )
	{
		precacheitem( missile_weap );
	}

	level thread tvj_on_connect();
}

tvj_mod_supported()
{
	if ( getdvar( "scr_tvjavelin_mods" ) == "" )
	{
		setdvar( "scr_tvjavelin_mods", "mp_mw3_launchers mp_mw3_weapons_lite mp_weaponforge" );
	}

	fs = tolower( getdvar( "fs_game" ) );

	if ( fs == "" )
	{
		return false;
	}

	mods = strtok( tolower( getdvar( "scr_tvjavelin_mods" ) ), " " );

	for ( i = 0; i < mods.size; i++ )
	{
		if ( issubstr( fs, mods[i] ) )
		{
			return true;
		}
	}

	return false;
}

tvj_init_dvar_int( dvarname, defaultval )
{
	if ( getdvar( dvarname ) == "" )
	{
		setdvar( dvarname, defaultval );
	}
}

tvj_init_dvar_float( dvarname, defaultval )
{
	if ( getdvar( dvarname ) == "" )
	{
		setdvar( dvarname, defaultval );
	}
}

tvj_init_dvar_str( dvarname, defaultval )
{
	if ( getdvar( dvarname ) == "" )
	{
		setdvar( dvarname, defaultval );
	}
}

tvj_on_connect()
{
	level endon( "game_ended" );

	for ( ;; )
	{
		level waittill( "connected", player );
		player thread tvj_on_spawn();
	}
}

tvj_on_spawn()
{
	self endon( "disconnect" );

	for ( ;; )
	{
		self waittill( "spawned_player" );
		self.tvjavelin_active = 0;
		self thread tvj_fire_watcher();
	}
}

tvj_is_bot()
{
	if ( isdefined( self.pers ) && isdefined( self.pers["isBot"] ) && self.pers["isBot"] )
	{
		return true;
	}

	if ( self istestclient() )
	{
		return true;
	}

	return false;
}

tvj_fire_watcher()
{
	self notify( "tvj_fire_watcher" );
	self endon( "tvj_fire_watcher" );
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );

	for ( ;; )
	{
		self waittill( "missile_fire", missile, weaponname );

		mode = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin", 2 );

		if ( mode <= 0 )
		{
			continue;
		}

		if ( !isdefined( weaponname ) || weaponname != "javelinmw3_mp" )
		{
			continue;
		}

		if ( self tvj_is_bot() )
		{
			continue;
		}

		if ( self maps\mp\_utility::isusingremote() )
		{
			continue;
		}

		if ( isdefined( self.tvjavelin_active ) && self.tvjavelin_active )
		{
			continue;
		}

		if ( !isalive( self ) )
		{
			continue;
		}

		if ( mode == 2 )
		{
			self thread tvj_script_flight( missile );
		}
		else
		{
			self tvj_launch_tv_missile( missile );
		}
	}
}

tvj_launch_tv_missile( old_missile )
{
	orig_pos = undefined;

	if ( isdefined( old_missile ) )
	{
		orig_pos = old_missile.origin;
		old_missile delete();
	}

	forward = anglestoforward( self getplayerangles() );
	startpos = self geteye() + forward * 60;
	targetpos = startpos + forward * 1000;

	missile_weap = getdvar( "scr_tvjavelin_missile" );

	if ( missile_weap == "" )
	{
		missile_weap = "remote_missile_missile_mp";
	}

	rocket = magicbullet( missile_weap, startpos, targetpos, self );

	if ( !isdefined( rocket ) )
	{
		return;
	}

	if ( maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_debug", 0 ) )
	{
		if ( isdefined( orig_pos ) )
		{
			self iprintln( "tvj: orig=" + orig_pos + " start=" + startpos );
		}
		else
		{
			self iprintln( "tvj: orig=undef start=" + startpos );
		}
	}

	forceanglevector = vectornormalize( targetpos - startpos );
	rocket.angles = vectortoangles( forceanglevector );
	rocket.targetname = "remote_missile";
	rocket.team = self.team;
	rocket setteam( self.team );
	rocket.owner = self;
	rocket.killcament = self;

	rocket thread tvj_missile_damage();

	self.tvjavelin_active = 1;
	self maps\mp\_utility::setusingremote( "remote_missile_mp" );
	self disableweaponcycling();
	self linktomissile( rocket, 1 );

	vision_used = 0;

	if ( maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_vision", 1 ) && isdefined( level.remote_missile_vision ) )
	{
		self useservervisionset( 1 );
		self setvisionsetforplayer( level.remote_missile_vision, 1 );
		vision_used = 1;
	}

	hud_mode = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_hud", 2 );

	if ( hud_mode > 0 )
	{
		self setclientflag( 2 );
	}

	if ( hud_mode == 1 )
	{
		self maps\mp\killstreaks\_remotemissile::create_missile_hud( rocket );
	}

	rocket maps\mp\killstreaks\_remotemissile::missile_sound_play( self );
	snd_first = rocket.snd_first;
	snd_third = rocket.snd_third;

	timeout = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_timeout", 12.0 );

	if ( timeout < 1.0 )
	{
		timeout = 1.0;
	}

	self thread tvj_watch_missile_death( rocket, hud_mode, vision_used, snd_first, snd_third );
	self thread tvj_watch_missile_deleted( rocket, hud_mode, vision_used, snd_first, snd_third );
	self thread tvj_watch_player_event( "death", rocket, hud_mode, vision_used, snd_first, snd_third );
	self thread tvj_watch_player_event( "disconnect", rocket, hud_mode, vision_used, snd_first, snd_third );
	self thread tvj_watch_player_event( "joined_team", rocket, hud_mode, vision_used, snd_first, snd_third );
	self thread tvj_watch_player_event( "joined_spectators", rocket, hud_mode, vision_used, snd_first, snd_third );
	self thread tvj_watch_game_end( rocket, hud_mode, vision_used, snd_first, snd_third );
	self thread tvj_watch_timeout( timeout, rocket, hud_mode, vision_used, snd_first, snd_third );

	if ( maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_detonate", 1 ) )
	{
		self thread tvj_watch_early_detonate( rocket );
	}
}

tvj_missile_damage()
{
	self endon( "death" );
	self endon( "deleted" );
	self setcandamage( 1 );
	self.health = 99999;

	for ( ;; )
	{
		self waittill( "damage", damage, attacker, direction_vec, point, meansofdeath, tagname, modelname, partname, weapon );

		if ( isdefined( self.owner ) )
		{
			self.owner sendkillstreakdamageevent( int( damage ) );
		}

		self detonate();
	}
}

tvj_watch_early_detonate( rocket )
{
	self endon( "tvjavelin_done" );
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "joined_team" );
	self endon( "joined_spectators" );
	rocket endon( "death" );
	rocket endon( "deleted" );
	level endon( "game_ended" );

	while ( self attackbuttonpressed() )
	{
		wait 0.05;
	}

	wait 0.1;

	for ( ;; )
	{
		if ( self attackbuttonpressed() )
		{
			if ( isdefined( rocket ) )
			{
				rocket detonate();
			}

			return;
		}

		wait 0.05;
	}
}

tvj_watch_missile_death( rocket, hud_mode, vision_used, snd_first, snd_third )
{
	self endon( "tvjavelin_done" );
	self endon( "disconnect" );
	rocket endon( "deleted" );
	rocket waittill( "death" );
	self tvj_end( rocket, "missile_death", hud_mode, vision_used, snd_first, snd_third );
}

tvj_watch_missile_deleted( rocket, hud_mode, vision_used, snd_first, snd_third )
{
	self endon( "tvjavelin_done" );
	self endon( "disconnect" );
	rocket endon( "death" );
	rocket waittill( "deleted" );
	self tvj_end( rocket, "missile_deleted", hud_mode, vision_used, snd_first, snd_third );
}

tvj_watch_player_event( eventname, rocket, hud_mode, vision_used, snd_first, snd_third )
{
	self endon( "tvjavelin_done" );
	self waittill( eventname );
	self tvj_end( rocket, eventname, hud_mode, vision_used, snd_first, snd_third );
}

tvj_watch_game_end( rocket, hud_mode, vision_used, snd_first, snd_third )
{
	self endon( "tvjavelin_done" );
	self endon( "disconnect" );
	level waittill( "game_ended" );
	self tvj_end( rocket, "game_ended", hud_mode, vision_used, snd_first, snd_third );
}

tvj_watch_timeout( timeout, rocket, hud_mode, vision_used, snd_first, snd_third )
{
	self endon( "tvjavelin_done" );
	self endon( "disconnect" );
	rocket endon( "death" );
	rocket endon( "deleted" );
	level endon( "game_ended" );
	wait( timeout );
	self tvj_end( rocket, "timeout", hud_mode, vision_used, snd_first, snd_third );
}

tvj_end( rocket, reason, hud_mode, vision_used, snd_first, snd_third )
{
	if ( isdefined( self ) )
	{
		if ( !isdefined( self.tvjavelin_active ) || !self.tvjavelin_active )
		{
			return;
		}

		self.tvjavelin_active = 0;
		self notify( "tvjavelin_done" );
		self notify( "remotemissile_done" );

		if ( maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_debug", 0 ) )
		{
			self iprintln( "tvj: end=" + reason );
		}

		if ( hud_mode == 1 )
		{
			self maps\mp\killstreaks\_remotemissile::destroy_missile_hud();
		}

		if ( hud_mode > 0 )
		{
			self clearclientflag( 2 );
		}

		if ( vision_used )
		{
			self useservervisionset( 0 );
		}

		self unlinkfrommissile();
		self maps\mp\killstreaks\_killstreaks::clearusingremote();
		self freezecontrols( 0 );
		self enableweaponcycling();
	}

	if ( isdefined( snd_first ) )
	{
		snd_first delete();
	}

	if ( isdefined( snd_third ) )
	{
		snd_third delete();
	}

	if ( isdefined( rocket ) )
	{
		if ( reason == "timeout" )
		{
			rocket detonate();
		}
		else if ( reason != "missile_death" && reason != "missile_deleted" )
		{
			rocket delete();
		}
	}
}

/* ---------------- mode 2: script-steered flight ---------------- */

tvj_script_flight( old_missile )
{
	self.tvjavelin_active = 1;

	if ( isdefined( old_missile ) )
	{
		old_missile delete();
	}

	view = self getplayerangles();
	dir = anglestoforward( view );
	pos = self geteye() + dir * 40;
	camback = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_camback", 60.0 );

	rocket = spawn( "script_model", pos );
	rmodel = getdvar( "scr_tvjavelin_model" );
	if ( rmodel == "" )
	{
		rmodel = "t6_wpn_launch_smaw_missile";
	}
	rocket setmodel( rmodel );
	rocket.angles = vectortoangles( dir );
	rocket playloopsound( "wpn_javelinmw3_loop_flame" );

	/* Lodestar trail on a tag_origin carrier linked to the rocket */
	trail = undefined;

	if ( isdefined( level.tvj_trail_fx ) )
	{
		/* behind the rocket so the smoke stays out of the nose camera */
		trailback = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_trailback", 60.0 );
		trail = spawn( "script_model", pos - dir * trailback );
		trail setmodel( "tag_origin" );
		trail.angles = rocket.angles;
		trail linkto( rocket );
		trail thread tvj_trail_start();
	}

	camview = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_camview", 1 );
	camfwd = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_camfwd", 12.0 );
	cam = spawn( "script_model", tvj_cam_pos( pos, dir, camview, camback, camfwd ) );
	cam setmodel( "tag_origin" );
	cam.angles = rocket.angles;

	if ( camview == 1 )
	{
		/* nose view: the owner must not see the inside of the rocket model */
		rocket setinvisibletoplayer( self );

		if ( isdefined( trail ) )
		{
			trail setinvisibletoplayer( self );
		}
	}

	hold = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_hold", 2 );
	anchor = undefined;
	self maps\mp\_utility::setusingremote( "remote_missile_mp" );
	self disableweaponcycling();
	/* the fire button detonates the missile; the body must not shoot */
	self allowattack( 0 );
	/* allowattack alone did not stop it in game: an empty javelin auto-
	   switches to the primary, which then fired on the detonate click.
	   Keep the (empty) javelin in hand until the flight ends. Its reserve
	   is parked so it cannot reload and fire a 2nd rocket; a click is a
	   dry fire. (disableweaponfire is ZM-only: unresolved in MP.) */
	self.tvj_stash_stock = 0;

	if ( self hasweapon( "javelinmw3_mp" ) )
	{
		self.tvj_stash_stock = self getweaponammostock( "javelinmw3_mp" );
		self setweaponammostock( "javelinmw3_mp", 0 );
	}
	self thread tvj_hold_javelin( "javelinmw3_mp" );

	if ( hold == 1 )
	{
		self freezecontrols( 1 );
	}
	else if ( hold == 2 )
	{
		anchor = spawn( "script_model", self.origin );
		anchor setmodel( "tag_origin" );
		anchor.angles = ( 0, view[1], 0 );
		self playerlinktodelta( anchor, "tag_origin", 1, 180, 180, 85, 85 );
	}

	usecam = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_cam", 1 );

	if ( usecam )
	{
		self camerasetposition( cam );
		self camerasetlookat();
		self cameraactivate( 1 );
	}

	overlay = undefined;

	if ( usecam )
	{
		overlay = self tvj_overlay_create();
	}

	tvj_log( "launch hold=" + hold + " cam=" + usecam + " camview=" + camview + " overlay=" + isdefined( overlay ) + " view=" + view + " dir=" + dir );

	reason = self tvj_script_fly( rocket, cam, dir, camback, hold );

	if ( isdefined( self ) )
	{
		if ( usecam )
		{
			self cameraactivate( 0 );
		}

		if ( hold == 1 )
		{
			self freezecontrols( 0 );
		}
		else if ( hold == 2 )
		{
			self unlink();
		}

		self maps\mp\killstreaks\_killstreaks::clearusingremote();
		self enableweaponcycling();
		self notify( "tvj_flight_end" );
		self thread tvj_restore_attack( "javelinmw3_mp" );

		if ( maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_debug", 0 ) )
		{
			self iprintln( "tvj4: end=" + reason );
		}
	}

	tvj_log( "end " + reason );

	if ( isdefined( overlay ) )
	{
		foreach ( h in overlay )
		{
			if ( isdefined( h ) )
			{
				h destroy();
			}
		}
	}

	if ( isdefined( anchor ) )
	{
		anchor delete();
	}

	if ( isdefined( cam ) )
	{
		cam delete();
	}

	if ( isdefined( trail ) )
	{
		trail delete();
	}

	if ( isdefined( rocket ) )
	{
		rocket stoploopsound();
		rocket delete();
	}

	wait 0.1;

	if ( isdefined( self ) )
	{
		self.tvjavelin_active = 0;
	}
}

tvj_trail_start()
{
	self endon( "death" );
	/* fx needs the entity to exist on the client first */
	wait 0.05;

	if ( isdefined( level.tvj_trail_fx ) )
	{
		playfxontag( level.tvj_trail_fx, self, "tag_origin" );
	}
}

tvj_hold_javelin( weap )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "tvj_flight_end" );

	for ( i = 0; i < 1000; i++ )
	{
		if ( self hasweapon( weap ) && self getcurrentweapon() != weap )
		{
			self switchtoweapon( weap );
		}

		wait 0.05;
	}
}

tvj_restore_attack( weap )
{
	self endon( "disconnect" );
	/* wait for the detonate press to be released, else the body fires */
	for ( i = 0; i < 40; i++ )
	{
		if ( !self attackbuttonpressed() )
		{
			break;
		}

		wait 0.05;
	}

	self allowattack( 1 );

	if ( isdefined( self.tvj_stash_stock ) && self.tvj_stash_stock > 0 && self hasweapon( weap ) )
	{
		self setweaponammostock( weap, self getweaponammostock( weap ) + self.tvj_stash_stock );
	}

	self.tvj_stash_stock = 0;

	/* javelin left empty: do the auto-switch the flight suppressed */
	if ( isalive( self ) && self getcurrentweapon() == weap && self getweaponammoclip( weap ) + self getweaponammostock( weap ) <= 0 )
	{
		foreach ( w in self getweaponslistprimaries() )
		{
			if ( w != weap && self getweaponammoclip( w ) + self getweaponammostock( w ) > 0 )
			{
				self switchtoweapon( w );
				break;
			}
		}
	}
}

tvj_finite( v, def )
{
	/* NaN fails both compares, Inf fails the range: both -> def */
	if ( v >= -100000 && v <= 100000 )
	{
		return v;
	}

	return def;
}

tvj_angle_wrap( a )
{
	/* no loops: a v4 while-loop here hung the server on a huge value */
	a = tvj_finite( a, 0 );
	return a - 360 * floor( ( a + 180 ) / 360 );
}

tvj_clamp( v, lo, hi )
{
	if ( v >= lo && v <= hi )
	{
		return v;
	}

	if ( v > hi )
	{
		return hi;
	}

	if ( v < lo )
	{
		return lo;
	}

	return lo + ( hi - lo ) * 0.5;
}

tvj_script_fly( rocket, cam, dir, camback, hold )
{
	/* no endon here: the caller must always run its cleanup */
	team = self.team;
	speed = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_speed", 600.0 );
	turnrate = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_turnrate", 140.0 );
	keyrate = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_keyrate", 1.0 );
	timeout = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_timeout", 12.0 );
	candet = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_detonate", 1 );
	inputmode = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_input", 1 );
	invert = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_invert", 0 );
	debug = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_debug", 0 );
	step = speed * 0.05;
	maxturn = turnrate * 0.05;
	ticks = int( timeout * 20 );
	released = 0;

	rang = vectortoangles( dir );
	rpitch = tvj_angle_wrap( rang[0] );
	ryaw = rang[1];

	view0 = self getplayerangles();
	rpitch0 = rpitch;
	ryaw0 = ryaw;
	keyp = 0;
	keyy = 0;
	ftp = rpitch;
	fty = ryaw;
	smooth = tvj_clamp( maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_smooth", 0.4 ), 0.05, 1 );
	movemode = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_move", 1 );
	camview = maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_camview", 1 );
	camfwd = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_camfwd", 12.0 );

	for ( i = 0; i < ticks; i++ )
	{
		if ( !isdefined( self ) )
		{
			return "disconnect";
		}

		if ( !isalive( self ) )
		{
			return "death";
		}

		if ( self.team != team || self.sessionstate != "playing" )
		{
			return "team";
		}

		if ( isdefined( level.gameended ) && level.gameended )
		{
			return "game_ended";
		}

		if ( candet )
		{
			if ( !released )
			{
				if ( !self attackbuttonpressed() && i >= 2 )
				{
					released = 1;
				}
			}
			else if ( self attackbuttonpressed() )
			{
				self tvj_script_explode( rocket.origin, dir );
				return "detonate";
			}
		}

		/* absolute: target = launch angles + view turned since launch */
		cur = self getplayerangles();
		mv = self getnormalizedmovement();

		if ( debug && i < 40 && i % 4 == 0 )
		{
			tvj_log( "t=" + i + " view=" + cur );
		}

		mvf = tvj_clamp( tvj_finite( mv[0], 0 ), -1, 1 );
		mvr = tvj_clamp( tvj_finite( mv[1], 0 ), -1, 1 );
		tpitch = rpitch0;
		tyaw = ryaw0;

		if ( inputmode != 2 )
		{
			vp = tvj_angle_wrap( cur[0] - view0[0] );
			vy = tvj_angle_wrap( cur[1] - view0[1] );

			if ( invert )
			{
				vp = 0 - vp;
			}

			tpitch = tpitch + vp;
			tyaw = tyaw + vy;
		}

		if ( inputmode != 1 )
		{
			/* move keys accumulate an extra offset */
			keyp = tvj_clamp( keyp - mvf * maxturn * keyrate, -170, 170 );
			keyy = tvj_angle_wrap( keyy - mvr * maxturn * keyrate );
		}

		tpitch = tvj_clamp( tpitch + keyp, -85, 85 );
		tyaw = tvj_angle_wrap( tyaw + keyy );
		/* low-pass the target (first order, cannot overshoot); v6 filtered the
		   turn speed instead, which oscillated after hard turns */
		ftp = ftp + ( tpitch - ftp ) * smooth;
		fty = tvj_angle_wrap( fty + tvj_angle_wrap( tyaw - fty ) * smooth );
		dpitch = tvj_clamp( ftp - rpitch, 0 - maxturn, maxturn );
		dyaw = tvj_clamp( tvj_angle_wrap( fty - ryaw ), 0 - maxturn, maxturn );
		rpitch = tvj_clamp( rpitch + dpitch, -89, 89 );
		ryaw = tvj_angle_wrap( ryaw + dyaw );

		if ( debug && ( i < 60 || i % 10 == 0 ) && i % 2 == 0 )
		{
			tvj_log( "t=" + i + " rocket=(" + rpitch + "," + ryaw + ")" );
		}

		rangles = ( rpitch, ryaw, 0 );
		dir = anglestoforward( rangles );

		nextpos = rocket.origin + dir * step;
		trace = bullettrace( rocket.origin, nextpos + dir * 16, 1, rocket );

		if ( trace["fraction"] < 1 )
		{
			self tvj_script_explode( trace["position"], dir );
			return "impact";
		}

		if ( movemode == 1 )
		{
			/* direct set, client interpolates between snapshots */
			rocket.origin = nextpos;
			rocket.angles = rangles;
			cam.origin = tvj_cam_pos( nextpos, dir, camview, camback, camfwd );
			cam.angles = rangles;
		}
		else
		{
			rocket moveto( nextpos, 0.05 );
			rocket rotateto( rangles, 0.05 );
			cam moveto( tvj_cam_pos( nextpos, dir, camview, camback, camfwd ), 0.05 );
			cam rotateto( rangles, 0.05 );
		}

		wait 0.05;
	}

	self tvj_script_explode( rocket.origin, dir );
	return "timeout";
}

tvj_script_explode( pos, dir )
{
	blast = magicbullet( "javelinmw3_mp", pos - dir * 24, pos + dir * 64, self );

	if ( isdefined( blast ) )
	{
		blast detonate( self );
		tvj_log( "blast detonated at " + pos );
	}
	else
	{
		tvj_log( "blast magicbullet returned undefined" );
	}
}

tvj_log( msg )
{
	if ( maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_debug", 0 ) )
	{
		println( "tvj8: " + msg );
	}
}

tvj_cam_pos( pos, dir, camview, camback, camfwd )
{
	if ( camview == 1 )
	{
		return pos + dir * camfwd;
	}

	return pos - dir * camback;
}

tvj_overlay_create()
{
	/* returns an array of hud elems (overlay + optional black bars) */
	mat = getdvar( "scr_tvjavelin_overlay" );

	if ( mat == "" || mat == "none" )
	{
		return undefined;
	}

	/*
	   hudelem width/height go over the network in 10 bits (t6mp.exe hudelem
	   field table: width = 2-byte field, 10 bits), so anything above 1023
	   wraps (1920 -> 896, which squeezed the 4:1 xm25 image). Use the
	   fullscreen alignment (horizontal unit = screen width / 640) with the
	   widest legal width and derive the height that keeps the image ratio.
	*/
	aspect = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_ovl_aspect", 1.7778 );
	ratio = maps\mp\_utility::getdvarfloatdefault( "scr_tvjavelin_ovl_ratio", 4.0 );
	w = 1023;
	h = int( w * 480 * aspect / ( 640 * ratio ) );

	if ( h > 480 )
	{
		h = 480;
		w = int( h * 640 * ratio / ( 480 * aspect ) );
	}

	huds = [];
	hud = newclienthudelem( self );
	hud.alignx = "center";
	hud.aligny = "middle";
	hud.horzalign = "fullscreen";
	hud.vertalign = "fullscreen";
	hud.x = 320;
	hud.y = 240;
	hud.sort = 1;
	hud.hidewheninmenu = 1;
	hud.immunetodemogamehudsettings = 1;
	hud setshader( mat, w, h );
	huds[huds.size] = hud;

	bar = int( ( 480 - h ) / 2 ) + 1;

	if ( bar > 1 && maps\mp\_utility::getdvarintdefault( "scr_tvjavelin_ovl_bars", 1 ) )
	{
		huds[huds.size] = self tvj_overlay_bar( "top", 0, bar );
		huds[huds.size] = self tvj_overlay_bar( "bottom", 480, bar );
	}

	tvj_log( "overlay w=" + w + " h=" + h + " bar=" + bar );
	return huds;
}

tvj_overlay_bar( aligny, y, bar )
{
	hud = newclienthudelem( self );
	hud.alignx = "left";
	hud.aligny = aligny;
	hud.horzalign = "fullscreen";
	hud.vertalign = "fullscreen";
	hud.x = 0;
	hud.y = y;
	hud.sort = 0;
	hud.color = ( 0, 0, 0 );
	hud.hidewheninmenu = 1;
	hud.immunetodemogamehudsettings = 1;
	hud setshader( "white", 640, bar );
	return hud;
}
