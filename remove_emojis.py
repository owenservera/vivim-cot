"""
Remove emojis from all source code files in the project.
This script finds and replaces emoji characters with text alternatives.
"""

import re
import os
from pathlib import Path

# Emoji to text replacements
EMOJI_REPLACEMENTS = {
    '[AITK]': '[AITK]',
    'Wrench': '[Fix]',
    '[Firefox]': '[Firefox]',
    '[Reset]': '[Reset]',
    'Wastebasket': '[Uninstall]',
    '[Start]': '[Start]',
    '[Stop]': '[Stop]',
    '[Refresh]': '[Refresh]',
    '[Chat]': '[Chat]',
    '[Providers]': '[Providers]',
    'Clipboard': '[Status]',
    '[Warning]': '[Warning]',
    '[OK]': '[OK]',
    '[Error]': '[Error]',
    '[Green]': '[Green]',
    '[Red]': '[Red]',
    '[Yellow]': '[Yellow]',
    '[Memo]': '[Prompt]',
    '[Response]': '[Response]',
    '[Search]': '[Search]',
    'BarChart': '[Stats]',
    '[Quick]': '[Quick]',
    '[Folder]': '[Folder]',
    '[File]': '[File]',
    'Locked': '[Security]',
    'Unlocked': '[Open]',
    '[CLI]': '[CLI]',
    '[Web]': '[Web]',
    '[Docs]': '[Docs]',
    '[Bug]': '[Bug]',
    '[Target]': '[Target]',
    '[UI]': '[UI]',
    'ChartUp': '[Metrics]',
    'TestTube': '[Test]',
    '[Success]': '[Success]',
    'Pushpin': '[Pin]',
    '[Tip]': '[Tip]',
    '[Help]': '[Help]',
    '[Info]': '[Info]',
    '[Hot]': '[Hot]',
    '[Star]': '[Star]',
    '[Package]': '[Package]',
    'Link': '[Link]',
    '[Download]': '[Download]',
    '[Upload]': '[Upload]',
    'Index': '[Archive]',
    '[List]': '[List]',
    '[Tag]': '[Tag]',
    '[Bookmark]': '[Bookmark]',
    'RoundPushpin': '[Location]',
    '[Time]': '[Time]',
    'Calendar': '[Date]',
    '[Bell]': '[Notify]',
    '[NoBell]': '[Mute]',
    'Gear': '[Settings]',
    'Wrench': '[Tools]',
    'Hammer': '[Build]',
    '[Save]': '[Save]',
    '[Disk]': '[Disk]',
    '[Database]': '[Database]',
    '[Desktop]': '[Desktop]',
    '[Mobile]': '[Mobile]',
    '[Plugin]': '[Plugin]',
    '[Extension]': '[Extension]',
    '[Theme]': '[Theme]',
    '[Color]': '[Color]',
    'TriangularRuler': '[Layout]',
    'Scissors': '[Cut]',
    'Clipboard': '[Copy]',
    'Paperclip': '[Attach]',
    '[Image]': '[Image]',
    '[Start]': '[Start]',
    '[Pause]': '[Pause]',
    '[Stop]': '[Stop]',
    '[Record]': '[Record]',
    '[Skip]': '[Skip]',
    '[Rewind]': '[Rewind]',
    '[Repeat]': '[Repeat]',
    '[Once]': '[Once]',
    '[Start]': '[Play]',
    '[Play/Pause]': '[Play/Pause]',
    '[Volume]': '[Volume]',
    '[Medium]': '[Medium]',
    '[Mute]': '[Mute]',
    '[Silent]': '[Silent]',
    '[Announce]': '[Announce]',
    '[Megaphone]': '[Megaphone]',
    '[Bell]': '[Bell]',
    '[NoBell]': '[NoBell]',
    '[Mail]': '[Mail]',
    '[Email]': '[Email]',
    '[Inbox]': '[Inbox]',
    '[Sent]': '[Sent]',
    '[Mailbox]': '[Mailbox]',
    '[Mail]': '[Mail]',
    '[Post]': '[Post]',
    '[Empty]': '[Empty]',
    '[Postbox]': '[Postbox]',
    '[Edit]': '[Edit]',
    '[Pen]': '[Pen]',
    '[Fountain]': '[Fountain]',
    '[Memo]': '[Memo]',
    '[Brief]': '[Brief]',
    '[Folder]': '[Folder]',
    '[OpenFolder]': '[OpenFolder]',
    'Index': ['Index'],
    'Calendar': ['Calendar'],
    'TearOff': ['TearOff'],
    'Spiral': ['Spiral'],
    'CalendarSpiral': ['CalendarSpiral'],
    'IndexCards': ['IndexCards'],
    'ChartUp': ['ChartUp'],
    'ChartDown': ['ChartDown'],
    'BarChart': ['BarChart'],
    'Clipboard': ['Clipboard'],
    'Pushpin': ['Pushpin'],
    'RoundPushpin': ['RoundPushpin'],
    'Paperclip': ['Paperclip'],
    'LinkedPaperclips': ['LinkedPaperclips'],
    'StraightRuler': ['StraightRuler'],
    'TriangularRuler': ['TriangularRuler'],
    'Scissors': ['Scissors'],
    'CardFileBox': ['CardFileBox'],
    'FileCabinet': ['FileCabinet'],
    'Wastebasket': ['Wastebasket'],
    'Locked': ['Locked'],
    'Unlocked': ['Unlocked'],
    'LockedPen': ['LockedPen'],
    'LockedKey': ['LockedKey'],
    'Key': ['Key'],
    'OldKey': ['OldKey'],
    'Hammer': ['Hammer'],
    'Pick': ['Pick'],
    'HammerPick': ['HammerPick'],
    'HammerWrench': ['HammerWrench'],
    'Dagger': ['Dagger'],
    'CrossedSwords': ['CrossedSwords'],
    'Pistol': ['Pistol'],
    'BowArrow': ['BowArrow'],
    'Shield': ['Shield'],
    'Wrench': ['Wrench'],
    'NutBolt': ['NutBolt'],
    'Gear': ['Gear'],
    'Clamp': ['Clamp'],
    'Scale': ['Scale'],
    'Link': ['Link'],
    'Chains': ['Chains'],
    'Toolbox': ['Toolbox'],
    'Magnet': ['Magnet'],
    'Alembic': ['Alembic'],
    'TestTube': ['TestTube'],
    'PetriDish': ['PetriDish'],
    'Dna': ['Dna'],
    'Microscope': ['Microscope'],
    'Telescope': ['Telescope'],
    'Satellite': ['Satellite'],
    'Syringe': ['Syringe'],
    'Pill': ['Pill'],
    'Door': ['Door'],
    'Bed': ['Bed'],
    'Couch': ['Couch'],
    'Chair': ['Chair'],
    'Toilet': ['Toilet'],
    'Shower': ['Shower'],
    'Bathtub': ['Bathtub'],
    'Lotion': ['Lotion'],
    'SafetyPin': ['SafetyPin'],
    'Broom': ['Broom'],
    'Basket': ['Basket'],
    'RollOfPaper': ['RollOfPaper'],
    'Soap': ['Soap'],
    'Sponge': ['Sponge'],
    'FireExtinguisher': ['FireExtinguisher'],
    'ShoppingCart': ['ShoppingCart'],
    'Cigarette': ['Cigarette'],
    'Coffin': ['Coffin'],
    'FuneralUrn': ['FuneralUrn'],
    'Moai': ['Moai'],
    'AtmSign': ['AtmSign'],
    'LitterInBinSign': ['LitterInBinSign'],
    'PotableWater': ['PotableWater'],
    'WheelchairSymbol': ['WheelchairSymbol'],
    'MensRoom': ['MensRoom'],
    'WomensRoom': ['WomensRoom'],
    'Restroom': ['Restroom'],
    'BabySymbol': ['BabySymbol'],
    'WaterCloset': ['WaterCloset'],
    'PassportControl': ['PassportControl'],
    'Customs': ['Customs'],
    'BaggageClaim': ['BaggageClaim'],
    'LeftLuggage': ['LeftLuggage'],
}

# Regex pattern to match emojis
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map symbols
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U00002702-\U000027B0"  # dingbats
    "\U000024C2-\U0001F251"  # enclosed characters
    "\U0001f926-\U0001f937"  # people
    "\U00010000-\U0010ffff"  # high plane
    "\u2640-\u2642"  # gender
    "\u2600-\u2B55"  # misc symbols
    "\u200d"  # zero width joiner
    "\u23cf"  # eject
    "\u23e9"  # fast forward
    "\u231a"  # watch
    "\ufe0f"  # variation selector
    "\u3030"  # wavy dash
    "\u303d"  # part alternation mark
    "\u231a"  # hourglass
    "\u231b"  # hourglass done
    "\u2328"  # keyboard
    "\u23cf"  # eject
    "\u23ed"  # next track
    "\u23ef"  # play/pause
    "\u23f1"  # stopwatch
    "\u23f2"  # timer
    "\u23f8"  # pause
    "\u23fa"  # record
    "]+",
    flags=re.UNICODE
)


def remove_emojis(text, replacement=''):
    """Remove emojis from text, optionally replacing with a string."""
    # First apply specific replacements
    for emoji, repl in EMOJI_REPLACEMENTS.items():
        if isinstance(repl, list):
            repl = repl[0]
        text = text.replace(emoji, repl)
    
    # Then remove any remaining emojis
    return EMOJI_PATTERN.sub(replacement, text)


def process_file(file_path, dry_run=False):
    """Process a single file, removing emojis."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if file has emojis
        has_emojis = bool(EMOJI_PATTERN.search(content)) or any(emoji in content for emoji in EMOJI_REPLACEMENTS.keys())
        
        if not has_emojis:
            return False
        
        # Remove emojis
        new_content = remove_emojis(content)
        
        if not dry_run:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"  Fixed: {file_path}")
        else:
            print(f"  Would fix: {file_path}")
        
        return True
    
    except Exception as e:
        print(f"  Error processing {file_path}: {e}")
        return False


def main():
    """Main function to remove emojis from all source files."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Remove emojis from source code files')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be changed without modifying files')
    parser.add_argument('--path', default='.', help='Path to search (default: current directory)')
    parser.add_argument('--extensions', default='.py,.js,.html,.bat,.md,.txt,.json,.yaml,.yml', 
                       help='Comma-separated list of file extensions to process')
    
    args = parser.parse_args()
    
    # Get file extensions
    extensions = [ext.strip() for ext in args.extensions.split(',')]
    
    # Find all matching files
    root_path = Path(args.path)
    files_found = 0
    files_fixed = 0
    
    print(f"Searching for files with emojis in: {root_path.absolute()}")
    print(f"Extensions: {', '.join(extensions)}")
    print(f"Dry run: {args.dry_run}")
    print()
    
    for ext in extensions:
        ext = ext.lstrip('.')
        for file_path in root_path.rglob(f'*.{ext}'):
            # Skip certain directories
            if any(part.startswith('.') for part in file_path.parts):
                continue
            if any(part in ['__pycache__', 'node_modules', '.git', 'venv', 'env'] for part in file_path.parts):
                continue
            
            files_found += 1
            if process_file(file_path, args.dry_run):
                files_fixed += 1
    
    print()
    print(f"Files scanned: {files_found}")
    print(f"Files with emojis: {files_fixed}")
    
    if args.dry_run:
        print()
        print("This was a dry run. Run without --dry-run to actually remove emojis.")


if __name__ == '__main__':
    main()
