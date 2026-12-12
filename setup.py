from setuptools import setup, find_namespace_packages

setup(
      name='GraphEditor',
      version='0.0.1',
      description='Tool to work with graphs',
      author='Eldar Paplauski',
      author_email='eldarpoplauski111@gmail.com',
      packages=find_namespace_packages(include=['Calculator', 'Handler', 'Renderer', 'Store']),
      install_requires=['pygame>=2.6.1,<3'],
)