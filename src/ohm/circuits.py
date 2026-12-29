"""Example circuits. Lines are kept as typed: the columns are what joins them up."""
CIRCUITS = {
    'Op-amp, gain of 10': '''
IN o----
        [op^ U1]--.--o OUT
    .---          |
    +---[r 90k]---'
    {r 10k}
    {gnd}''',
    'Transistor amplifier': '''
                 {vcc 12V}
            .----'----.
            {r 47k}   {r 4.7k}
            |         +--[cp 10u]--o OUT
IN o--[c 1u]+-------[npn Q1]
            |         |
            {r 10k}   {r 1k}
            {gnd}     {gnd}''',
    'Differential pair': '''
                 {vcc 12V}
         .-------'-------.
       [pnp< Q3]-.-----[pnp Q4]
         +-------'       +--o OUT
IN+ o--[npn Q1]        [npn Q2]--o IN-
         '-------.-------'
                 {idc 1mA}
                 {vee -12V}''',
    '555 timer': '''
{vcc 5V}    .====NE555====.
+-------.--8!VCC          !
{r 10k} '--4!~RST         !
+----------7!DIS       OUT!3--o OUT
{r 47k}     !             !
+-------.--6!THR      CTRL!5--.
{c 10n} '--2!TRIG         !   {c 10n}
+----------1!GND          !   {gnd}
{gnd}       '============='
''',
    'Your own chip': '''
                  .====VCA88====.
IN o--[c 1u]-----1!IN+       VCC!8--[vcc 9V]
   .--[push S1]--2!~MUTE     OUT!7--[cp 10u]--o OUT
   +-------------3!AGND     VREF!6----.
   +-------------4!GND        CV!5----{pot 10k}
   {gnd}          '============='     {gnd}''',
    'Motor switch': '''
                        {vcc 12V}
                        +-----------.
                        {motor M1}  {d^ 1N4007}
                        +-----------'
PWM o--[r 100]--.----[nmos IRLZ44N]
                {r 10k} |
                {gnd}   {gnd}''',
    'Mains supply': '''
                      .---------.
.----------         --'         |
{vac 230V} [xfmr T1]     .--[bridge]--.----------[reg 7805]--.--o 5V
'----------         --.  |            {cp 470u}    |         {cp 10u}
                      '--|------'     {gnd}        {gnd}     {gnd}
                         {gnd}''',
    'LED and switch': '''
.--[sw S1]--[r 330]--.
|                    |
{bat 9V}             {led}
|                    |
'--------------------'
''',
}
DEMO = ['[vcc 5V]--[sw S1]--[r 330]--[led]--[gnd]', 'IN o--[r 1k]--*--[c 100n]--[gnd]', '[ant]--[cvar 365p]--[d]--[spk]--[gnd]', '[gnd]--[vac 230V]--[fuse 2A]--[motor M1]--[gnd]']


CIRCUITS = {k: v.strip('\n') for k, v in CIRCUITS.items()}
