/*
	charface.gsc - Draft server companion for MP facial animations.
	NOT INSTALLED anywhere; copy to storage\t6\scripts\mp\charface.gsc only for testing.

	Requires the client mod.ff override of clientscripts/mp/_load.csc to run
	init_clientfaceanim() and set level._faceanimcbfunc in MP.
	Even without this server script, the client runs face_alert (pf_alert_idle)
	on spawn; this server script enables reactive events (shoot / melee / pain / death)
	via maps\mp\_serverfaceanim_mp (present in common_mp.ff) and sendfaceevent().

	Dvars:
	  scr_charface      (int, 1=force on, 0=force off, unset=auto by fs_game)
	  scr_charface_mods (str, space-separated mod substrings, default: "_face weaponforge")
*/

init()
{
	if ( !charface_enabled() )
	{
		return;
	}

	// maps\mp\_serverfaceanim_mp::init() has an infinite connecting loop, so thread it
	thread maps\mp\_serverfaceanim_mp::init();
	level thread charface_on_connect();
}

charface_enabled()
{
	if ( getdvar( "scr_charface" ) != "" )
	{
		return getdvarint( "scr_charface" ) != 0;
	}

	if ( getdvar( "scr_charface_mods" ) == "" )
	{
		setdvar( "scr_charface_mods", "_face weaponforge" );
	}

	fs = tolower( getdvar( "fs_game" ) );

	if ( fs == "" )
	{
		return false;
	}

	mods = strtok( tolower( getdvar( "scr_charface_mods" ) ), " " );

	for ( i = 0; i < mods.size; i++ )
	{
		if ( issubstr( fs, mods[i] ) )
		{
			return true;
		}
	}

	return false;
}

charface_on_connect()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		player thread charface_on_spawn();
	}
}

charface_on_spawn()
{
	self endon( "disconnect" );

	for ( ;; )
	{
		self waittill( "spawned_player" );

		// Ensure serverfaceanim is active even if connecting fired before init()
		if ( !isdefined( level.face_event_handler ) )
		{
			self thread maps\mp\_serverfaceanim_mp::init_serverfaceanim();
		}
		else
		{
			self.do_face_anims = 1;
		}

		self thread charface_watch_fire();
		self thread charface_watch_melee();
		self thread charface_watch_damage();
		self thread charface_watch_death();
	}
}

charface_watch_fire()
{
	self endon( "disconnect" );
	self endon( "killed_player" );
	self endon( "spawned_player" );

	for ( ;; )
	{
		self waittill( "weapon_fired" );
		level notify( "face", "shoot", self );
	}
}

charface_watch_melee()
{
	self endon( "disconnect" );
	self endon( "killed_player" );
	self endon( "spawned_player" );

	was_melee = 0;

	for ( ;; )
	{
		wait 0.05;
		now_melee = self ismeleeing();

		if ( now_melee && !was_melee )
		{
			level notify( "face", "melee", self );
		}

		was_melee = now_melee;
	}
}

charface_watch_damage()
{
	self endon( "disconnect" );
	self endon( "killed_player" );
	self endon( "spawned_player" );

	prev_hp = self.health;

	for ( ;; )
	{
		wait 0.05;

		if ( self.health > 0 && self.health < prev_hp )
		{
			level notify( "face", "damage", self );
		}

		prev_hp = self.health;
	}
}

charface_watch_death()
{
	self endon( "disconnect" );
	self endon( "spawned_player" );

	self waittill( "killed_player" );
	level notify( "face", "death", self );
}
