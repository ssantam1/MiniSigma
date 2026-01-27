import discord
from discord import app_commands
from discord.ext import commands

import logging

logger = logging.getLogger("client.role")

class RoleDropdown(discord.ui.Select):
    def __init__(self, roles: list[discord.Role]):
        super().__init__(placeholder="Select a role...", min_values=0, max_values=len(roles))
        for role in roles:
            self.add_option(
                label=role.name,
                value=str(role.id),
                description=f"Select to toggle the {role.name} role",
                emoji="🎭"
            )

    async def resolve_roles(self, guild: discord.Guild, role_ids: list[str]) -> list[discord.Role]:
        roles = []
        for role_id in role_ids:
            role = guild.get_role(int(role_id))
            if role is None:
                continue
            roles.append(role)

        return roles

    async def callback(self, interaction: discord.Interaction):
        member = interaction.user
        if not isinstance(member, discord.Member) or interaction.guild is None:
            await interaction.response.send_message("This interaction can only be used in a server.", ephemeral=True)
            return
        
        selected_role_ids = self.values
        available_role_ids = [option.value for option in self.options]
        current_role_ids = [str(role.id) for role in member.roles if str(role.id) in available_role_ids]
    
        roles_to_add = await self.resolve_roles(interaction.guild, selected_role_ids)
        roles_to_remove = await self.resolve_roles(interaction.guild, [role_id for role_id in current_role_ids if role_id not in selected_role_ids])

        if roles_to_add:
            await member.add_roles(*roles_to_add)
            logger.info(f"Added roles {[role.name for role in roles_to_add]} to {member.name}.")
        
        if roles_to_remove:
            await member.remove_roles(*roles_to_remove)
            logger.info(f"Removed roles {[role.name for role in roles_to_remove]} from {member.name}.")

        await interaction.response.send_message("Your roles have been updated.", ephemeral=True)

class RoleButton(discord.ui.Button):
    def __init__(self, role: discord.Role):
        super().__init__(label=role.name, style=discord.ButtonStyle.primary)
        self.role = role
        self.custom_id = f"rolebutton_{role.id}"

    async def callback(self, interaction: discord.Interaction):
        member = interaction.user
        if not isinstance(member, discord.Member):
            await interaction.response.send_message("This interaction can only be used in a server.", ephemeral=True)
            return

        if self.role in member.roles:
            await member.remove_roles(self.role)
            logger.info(f"Removed {self.role.name} role from {member.name}.")
            await interaction.response.send_message(f"Removed {self.role.mention} role.", ephemeral=True)
        else:
            await member.add_roles(self.role)
            logger.info(f"Added {self.role.name} role to {member.name}.")
            await interaction.response.send_message(f"Added {self.role.mention} role.", ephemeral=True)

class RoleCog(commands.Cog):
    def __init__(self, client: commands.Bot):
        self.client = client

    @commands.Cog.listener()
    async def on_ready(self):
        # Should probably be using db to store roles with buttons
        # but for now, we just add buttons for all roles in all guilds
        for guild in self.client.guilds:
            for role in guild.roles:
                view = discord.ui.View(timeout=None)
                view.add_item(RoleButton(role))
                self.client.add_view(view)

        logger.info("Role Cog is ready.")

    @app_commands.command(name="rolebutton", description="Creates a button for users to get a role")
    @app_commands.describe(role="The role that the button gives to users")
    @app_commands.guild_only()
    async def rolebutton(self, interaction: discord.Interaction, role: discord.Role):
        member = interaction.user
        if not isinstance(member, discord.Member) or interaction.guild is None:
            await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
            return

        # Check if the user has the required permissions
        if not member.guild_permissions.manage_roles:
            await interaction.response.send_message(
                "You do not have permission to create role buttons.",
                ephemeral=True
            )
            return
        
        # Check if the role is higher than the bot's highest role
        if role >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                "I cannot assign roles that are higher than or equal to my highest role.",
                ephemeral=True
            )
            return

        # Check if the role is higher than the user's highest role
        if role >= member.top_role:
            await interaction.response.send_message(
                "You cannot create a button for a role that is higher than your top role.",
                ephemeral=True
            )
            return

        # Create view with our button
        view = discord.ui.View(timeout=None)
        view.add_item(RoleButton(role))

        # Send the message with the button
        await interaction.response.send_message(
            f"Click the button to get the {role.mention} role:",
            view=view
        )

    @app_commands.command(name="roledropdown", description="Creates a dropdown for users to select roles")
    @app_commands.describe(roles="The roles that the dropdown will offer to users")
    @app_commands.guild_only()
    async def roledropdown(self, interaction: discord.Interaction, roles: discord.Role):
        member = interaction.user
        if not isinstance(member, discord.Member) or interaction.guild is None:
            await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
            return

        # Check if the user has the required permissions
        if not member.guild_permissions.manage_roles:
            await interaction.response.send_message(
                "You do not have permission to create role dropdowns.",
                ephemeral=True
            )
            return

        # Create view with our dropdown
        view = discord.ui.View(timeout=None)
        view.add_item(RoleDropdown([roles]))

        # Send the message with the dropdown
        await interaction.response.send_message(
            "Select roles from the dropdown below:",
            view=view
        )

async def setup(client: commands.Bot):
    await client.add_cog(RoleCog(client))