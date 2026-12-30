"""CreateMeetingsTable Migration."""

from masoniteorm.migrations import Migration


class CreateMeetingsTable(Migration):
    def up(self):
        """
        Run the migrations.
        """
        with self.schema.create("meetings") as table:
            table.increments("id")
            table.string("title", 255)
            table.text("description").nullable()
            table.datetime("start_time_utc")
            table.datetime("end_time_utc")
            table.integer("created_by").unsigned()
            table.string("status", 30).default("scheduled")
            table.timestamps()
            table.foreign("created_by").references("id").on("users")
         

    def down(self):
        """
        Revert the migrations.
        """
        self.schema.drop("meetings")
